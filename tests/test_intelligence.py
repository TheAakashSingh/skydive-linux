from skydive_linux.intelligence import analyze_project

def test_analyzes_python_symbols_and_imports(tmp_path):
    (tmp_path/"main.py").write_text("import json\nclass App:\n    def run(self):\n        return json.dumps({})\n",encoding="utf-8")
    result=analyze_project(tmp_path)
    assert result["summary"]["python_symbols"]==2
    assert result["dependency_references"][0]["name"]=="json"
