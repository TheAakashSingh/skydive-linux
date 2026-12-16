from skydive_linux.runtime import TaskManager, TaskState
from skydive_linux.storage.sqlite import SQLiteTaskStore

def test_tasks_survive_store_reopen(tmp_path):
    db = tmp_path / "state" / "tasks.sqlite3"
    store = SQLiteTaskStore(db)
    manager = TaskManager(store)
    task = manager.create("Persist this task")
    manager.transition(task.id, TaskState.OBSERVING)
    store.close()

    reopened = SQLiteTaskStore(db)
    restored = TaskManager(reopened).get(task.id)
    assert restored is not None
    assert restored.prompt == "Persist this task"
    assert restored.state is TaskState.OBSERVING
    assert db.stat().st_mode & 0o077 == 0
    reopened.close()
