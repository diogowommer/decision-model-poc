"""Official Laya HTTP surface restricted to this experiment's pinned encoder."""

import os


def create_app(model: str = "all"):
    if model == "all":
        from retention_ai.gateway import create_gateway

        return create_gateway()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["USE_TF"] = "0"

    import torch
    from laya import Router
    from laya.serve import create_app as laya_app

    from retention_ai.config import read_model_lock
    from retention_ai.model import checkpoint_path
    from retention_ai.openapi import document_systemone

    lock = read_model_lock(model)
    api_model = lock["api_model"]
    torch.set_num_threads(lock["threads"])
    torch.manual_seed(0)

    class PinnedRouter(Router):
        def route(self, state, questions=None, model=None, **kwargs):
            if model is not None and self.resolve(model) != api_model:
                raise ValueError(f"This PoC serves only the pinned {api_model} checkpoint")
            return super().route(state, questions, model=api_model, **kwargs)

    router = PinnedRouter(
        models={api_model: str(checkpoint_path(model))},
        device="cpu",
        default=api_model,
        max_loaded=1,
        vega=False,
        sha256_digests={api_model: lock["sha256"]},
    )
    router.preload([api_model])
    # Loading a verified local snapshot does not populate Agent.revision itself.
    router.load(api_model).revision = lock["revision"]
    app = laya_app(router=router)
    document_systemone(app, api_model)
    app.state.model_lock = lock
    return app
