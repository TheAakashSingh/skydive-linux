import subprocess
import sys

def test_package_module_entrypoint_reports_version():
    result=subprocess.run([sys.executable,"-m","skydive_linux","--version"],capture_output=True,text=True,check=True)
    assert result.stdout.startswith("skydive ")
