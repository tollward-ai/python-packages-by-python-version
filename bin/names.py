"""The packages we follow: the top of Top PyPI Packages without families of near-identical packages. python bin/names.py"""
import os,json,subprocess
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d=json.loads(subprocess.run(['curl','-sfL','--ssl-no-revoke','https://hugovk.github.io/top-pypi-packages/top-pypi-packages.min.json'],capture_output=True,check=True).stdout)
n=[x['project'] for x in d['rows'] if not x['project'].startswith(('types-','mypy-boto3-','nvidia-','pyobjc-framework','opentelemetry-instrumentation','apache-airflow-providers'))][:2000]
os.makedirs(R+'/out/meta',exist_ok=True); json.dump(n,open(R+'/out/names.json','w')); print(len(n),d['last_update'])
