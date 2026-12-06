from fastapi import APIRouter, Request

from ..tools.kill_switch import KillSwitch

router = APIRouter(prefix="/ai/kill-switch", tags=["kill-switch"])


def _kill_switch(request: Request) -> KillSwitch:
    kill_switch: KillSwitch = request.app.state.kill_switch
    return kill_switch


@router.get("")
def get_kill_switch(request: Request) -> dict[str, bool]:
    return {"active": _kill_switch(request).is_active}


@router.post("/activate")
def activate_kill_switch(request: Request) -> dict[str, bool]:
    _kill_switch(request).activate()
    return {"active": True}


@router.post("/deactivate")
def deactivate_kill_switch(request: Request) -> dict[str, bool]:
    _kill_switch(request).deactivate()
    return {"active": False}
