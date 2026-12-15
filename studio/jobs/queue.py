from concurrent.futures import ThreadPoolExecutor
from secrets import token_urlsafe
from threading import RLock, Event

from studio.core import Error, ErrorCode, Job, State, StudioError
from .store import Store
from .cache import digest


class Jobs:
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.store = Store(pipeline.cache.root)
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="studio")
        self.lock = RLock()
        self.active = {}
        self.closed = False

    def status(self, uid):
        return self.store.get(uid)

    def submit(self, request):
        req = request.model_copy(deep=True)
        self.pipeline.source(req)
        token = digest(req.model_dump())
        with self.lock:
            if self.closed:
                raise StudioError(ErrorCode.BUSY, "Servizio in chiusura.")
            for uid, (key, event) in self.active.items():
                if key == token and not event.is_set():
                    return self.status(uid)
            job = Job(id=token_urlsafe(18), asset_id=req.asset_id, version=req.version,
                      task=req.task, state=State.QUEUED, stage="in attesa")
            self.store.put(job)
            cancel = Event()
            self.active[job.id] = (token, cancel)
            self.pool.submit(self._execute, job.id, req, cancel)
            return job

    def _execute(self, uid, req, cancel):
        def stage(name, progress=None):
            with self.lock:
                if cancel.is_set():
                    raise StudioError(ErrorCode.INTERRUPTED, "Annullato.")
                job = self.status(uid)
                job.state, job.stage, job.progress = State.RUNNING, name, progress
                self.store.put(job)
        try:
            stage("avvio")
            result, key = self.pipeline.run(req, uid, stage, cancel)
            with self.lock:
                if not cancel.is_set():
                    self.pipeline.source(req)
                    job = self.status(uid)
                    job.state, job.stage = State.SUCCEEDED, "completato"
                    job.result, job.progress = result, 1.0
                    self.store.put(Job.model_validate_json(job.model_dump_json()), key)
                    self.active.pop(uid, None)
        except Exception as exc:
            with self.lock:
                if not cancel.is_set():
                    job = self.status(uid)
                    job.state, job.stage = State.FAILED, "errore"
                    job.error = (Error.model_validate(exc) if isinstance(exc, StudioError) else
                                 Error(code=ErrorCode.INTERNAL, message="Elaborazione non riuscita.", retryable=True))
                    self.store.put(job)
                    self.active.pop(uid, None)
        finally:
            with self.lock:
                self.active.pop(uid, None)

    def cancel(self, uid):
        with self.lock:
            job = self.status(uid)
            if uid in self.active:
                self.active[uid][1].set()
                job.state, job.stage = State.CANCELLED, "annullato"
                self.store.put(job)
            return job

    def upload(self, data):
        with self.lock:
            return self.pipeline.cache.upload(data)

    def document(self, uid, *, pdf=False):
        with self.lock:
            job = self.status(uid)
            if job.task != "prompt" or job.state != State.SUCCEEDED:
                raise StudioError(ErrorCode.NOT_FOUND, "Documento non disponibile.")
            folder = self.pipeline.cache.root / "results" / digest(["prompt", uid])
            path = folder / ("prompt.pdf" if pdf else "prompt.txt")
            if folder.is_symlink() or folder.is_junction() or path.is_symlink() or not path.is_file():
                raise StudioError(ErrorCode.NOT_FOUND, "Documento scaduto.")
            return path.read_bytes()

    def _image(self, uid, suffix):
        job, key, slot = self.store.candidate(uid)
        asset = self.pipeline.source(job)
        path = self.pipeline.cache.root / "results" / key / f"{slot}{suffix}.jpg"
        if not path.is_file():
            raise StudioError(ErrorCode.NOT_FOUND, "Miniatura scaduta.")
        return asset, path.read_bytes()

    def preview(self, uid):
        with self.lock:
            return self._image(uid, ".preview")[1]

    def save(self, uid, asset_id, version, **options):
        with self.lock:
            asset, data = self._image(uid, "")
            if (asset.id, asset.version) != (asset_id, version):
                raise StudioError(ErrorCode.ASSET_CHANGED, "Video o versione differenti.")
            return self.pipeline.writer.save(asset, data, **options)

    def clear(self):
        with self.lock:
            if self.active:
                raise StudioError(ErrorCode.BUSY, "Attendi la conclusione dei lavori.")
            self.pipeline.cache.clear()
            self.store.clear()

    def close(self):
        with self.lock:
            self.closed = True
            for uid in list(self.active):
                self.cancel(uid)
        self.pool.shutdown(wait=True)
