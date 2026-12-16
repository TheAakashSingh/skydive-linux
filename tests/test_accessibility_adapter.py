import pytest
import skydive_linux.desktop_runtime.accessibility as accessibility

class FakeAction:
    nActions=1
    def __init__(self): self.called=[]
    def getName(self,index): return "click"
    def doAction(self,index):
        self.called.append(index)
        return True

class FakeNode:
    def __init__(self,role,name,children=None,action=None):
        self.role,self.name=role,name
        self.children=children or []
        self.action=action or FakeAction()
    def getRoleName(self): return self.role
    def getName(self): return self.name
    def getChildCount(self): return len(self.children)
    def getChildAtIndex(self,index): return self.children[index]
    def queryAction(self): return self.action

class FakeDesktop(FakeNode):
    pass

class FakeRegistry:
    def __init__(self,desktop): self.desktop=desktop
    def getDesktop(self,index): return self.desktop

class FakePyAtSpi:
    def __init__(self,desktop): self.Registry=FakeRegistry(desktop)

def setup_tree(monkeypatch):
    button_action=FakeAction()
    button=FakeNode("push button","Save",action=button_action)
    password=FakeNode("password text","super-secret")
    window=FakeNode("frame","Editor",[button,password])
    desktop=FakeDesktop("desktop","",[window])
    monkeypatch.setattr(accessibility,"_load_pyatspi",lambda:FakePyAtSpi(desktop))
    return button_action

def test_accessibility_observation_returns_paths_and_redacts_password_names(monkeypatch):
    setup_tree(monkeypatch)
    result=accessibility.observe_accessibility()
    window=result["roots"][0]
    assert window["path"]==[0]
    assert window["children"][0]["path"]==[0,0]
    assert window["children"][0]["actions"]==["click"]
    assert window["children"][1]["name"]=="[REDACTED]"

def test_accessible_action_rechecks_target_identity(monkeypatch):
    action=setup_tree(monkeypatch)
    result=accessibility.perform_accessible_action([0,0],"click","push button","Save")
    assert result["performed"] is True
    assert action.called==[0]
    with pytest.raises(PermissionError,match="target changed"):
        accessibility.perform_accessible_action([0,0],"click","push button","Delete")

def test_accessible_action_blocks_password_controls_and_unsupported_actions(monkeypatch):
    setup_tree(monkeypatch)
    with pytest.raises(PermissionError,match="secure controls"):
        accessibility.perform_accessible_action([0,1],"click","password text","[REDACTED]")
    with pytest.raises(PermissionError):
        accessibility.perform_accessible_action([0,0],"type","push button","Save")
