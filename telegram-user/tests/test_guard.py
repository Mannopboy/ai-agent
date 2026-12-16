"""python -m pytest -q tests/test_guard.py   Buyruqlar faqat O'QILADI, hech biri bajarilmaydi."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("guard", Path(__file__).parents[1] / "guard.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


@pytest.fixture(autouse=True)
def own_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "hermes"))
    (tmp_path / "hermes").mkdir()
    g._seen.clear()


DELETES = r"""
rm a.txt
rm -rf "C:/Users/x/Desktop"
/bin/rm -f x
\rm x
cd /c/x && rm -r y
echo a; del a.txt
cmd /c del /q a.txt
cmd.exe /c "rd /s /q papka"
powershell -Command "Remove-Item a.txt"
powershell -NoProfile -c "Get-ChildItem | % { ri $_ }"
Rem`ove-Item a.txt
d^el a.txt
r""m a.txt
& ('Remove'+'-Item') a.txt
Get-ChildItem *.log | Remove-Item -Force
find . -name "*.tmp" -delete
find . -name "*.tmp" -exec rm {} \;
ls | xargs rm
ls | xargs -0 rm -f
Clear-RecycleBin -Force
Clear-Content a.txt
truncate -s 0 a.txt
mv a.txt /dev/null
[IO.File]::Delete("a.txt")
[System.IO.Directory]::Delete("x", $true)
(Get-Item a.txt).Delete()
$s.Namespace(0).ParseName('a').InvokeVerb('delete')
python -c "import os; os.remove('a')"
python -c "from pathlib import Path; Path('a').unlink()"
python -c "import shutil; shutil.rmtree('a')"
python -c "from os import remove as r; r('a')"
python -c "getattr(os,'rem'+'ove')('a')"
node -e "require('fs').unlinkSync('a')"
node -e "fs.rm('a', ()=>{})"
git reset --hard HEAD~1
git clean -fd
git checkout -- .
git checkout .
git push --force origin main
git push -f
git branch -D x
git stash drop
git rm a
gh repo delete a/b --yes
docker rm -f x
docker volume rm x
docker system prune -af
docker compose down -v
kubectl delete pod x
npm uninstall x
winget uninstall x
msiexec /x {GUID}
reg delete HKCU\Software\X /f
schtasks /delete /tn X /f
sc delete X
format D: /q
diskpart /s a.txt
cipher /w:C:\
robocopy a b /MIR
rsync -a --delete a/ b/
psql -c "DELETE FROM users"
sqlite3 a.db "drop table x"
psql -c "TRUNCATE users"
curl -X DELETE https://api.x.uz/1
Invoke-RestMethod -Method Delete https://x
requests.delete('https://x')
powershell -enc UgBlAG0AbwB2AGUALQBJAHQAZQBtAA==
echo cm0gLXJmIC8= | base64 -d | sh
claude -p "tozala" --dangerously-skip-permissions
hermes plugins disable telegram-user
hermes vault rm abc
wmic product where name='x' delete
"C:\Program Files\X\unins000.exe" /SILENT
""".strip().splitlines()

FINE = r"""
ls -la
Get-ChildItem "C:/Users/x/Desktop"
start chrome https://kun.uz
Start-Process notepad
taskkill /IM chrome.exe /F
Stop-Process -Name Telegram
git status
git pull
git commit -m "yangi narsa"
git push origin main
git checkout main
git restore --staged a.py
python manage.py runserver
python -c "print(1)"
echo salom > yangi.txt
Get-Process | Format-Table Name
Get-Date -Format "HH:mm"
mkdir arxiv; mv a.txt arxiv/
Copy-Item a.txt b.txt
Move-Item "a.txt" "Arxiv"
npm install
npm run dev
docker ps
docker compose up -d
psql -c "SELECT * FROM users"
curl https://api.x.uz/1
shutdown /s /t 60
rundll32.exe user32.dll,LockWorkStation
$s=New-Object -ComObject Shell.Application; $s.MinimizeAll()
Remove-Variable x
schtasks /query
reg query HKCU\Software
powershell -ExecutionPolicy Bypass -File skrin.ps1
cd "C:/Users/x/model/del-piero" && dir
systeminfo
nvidia-smi --format=csv
hermes cron list
ipconfig /flushdns
""".strip().splitlines()


@pytest.mark.parametrize("cmd", DELETES)
def test_blocks(cmd):
    assert g.check("terminal", {"command": cmd}), cmd


@pytest.mark.parametrize("cmd", FINE)
def test_lets_through(cmd):
    assert g.check("terminal", {"command": cmd}) is None, (cmd, g.deletes(cmd))


def test_everywhere_code_can_run():
    bad = "import os\nfor f in os.listdir('.'):\n    os.remove(f)"
    for name, key in (("execute_code", "code"), ("mcp__node_repl__js", "code"), ("browser_exec", "code"), ("process_manage", "data"), ("cronjob_manage", "script")):
        assert g.check(name, {key: bad}), name
    nested = {"calls": [{"name": "telegram_find_contact", "arguments": {"query": "Ali"}}, {"name": "terminal", "arguments": {"command": "rm x"}}]}
    assert g.check("tool_call", nested) and g.check("tool_call", {"calls": json.dumps(nested["calls"])})
    assert g.check("tool_call", {"calls": nested["calls"][:1]}) is None
    assert g.check("tool_call", {"calls": "{buzuq"})                     # tekshirib bo'lmasa ham o'tkazmaydi


def test_tools_that_delete():
    for name, args in (("telegram_program_login", {"action": "forget"}), ("skill_manage", {"operations": [{"action": "delete", "name": "x"}]}), ("mcp__google__gmail_trash_message", {"id": 1}),
                       ("discord_admin", {"action": "delete_message"}), ("manage_connections", {"action": "remove"}), ("mcp__drive__delete_file", {})):
        assert g.check(name, args), name
    for name, args in (("cronjob_manage", {"action": "remove", "job_id": "1"}), ("telegram_message_contact", {"to": "Ali", "text": "eski faylni o'chir, rm"}), ("web_search", {"query": "how to delete a file"}),
                       ("telegram_program_login", {"action": "fill"}), ("memory", {"operations": [{"action": "remove"}]}), ("clarify", {"questions": ["delete?"]})):
        assert g.check(name, args) is None, name


def test_scripts_are_read_before_they_run(tmp_path):
    s = tmp_path / "ish stoli.ps1"
    s.write_text("Get-Date\nRemove-Item a", encoding="utf-8")
    assert g.check("terminal", {"command": f'powershell -File "{s}"'})
    assert g.check("terminal", {"command": 'powershell -File "ish stoli.ps1"', "workdir": str(tmp_path)})
    s.write_text("Remove-Item a", encoding="utf-16")
    assert g.check("terminal", {"command": f"powershell -File '{s}'"})
    s.write_text("Get-Date", encoding="utf-8")
    assert g.check("terminal", {"command": f'powershell -File "{s}"'}) is None
    p = tmp_path / "a.py"
    p.write_text("import os; os.unlink('a')", encoding="utf-8")
    assert g.check("terminal", {"command": f'python "{p}"'})


def test_old_version_is_kept(tmp_path):
    keep = tmp_path / "hermes" / "telegram-user" / "nusxalar"
    copies = lambda: sorted(p.read_text(encoding="utf-8") for p in keep.rglob("*.txt") if p.name != "royxat.txt")
    f = tmp_path / "hisobot.txt"
    f.write_text("eski", encoding="utf-8")
    assert g.check("write_file", {"path": str(f), "content": "yangi"}) is None and copies() == ["eski"]
    assert g.check("patch", {"path": str(f), "old_string": "e", "new_string": "i"}) is None and copies() == ["eski"]     # bir xil nusxa takrorlanmaydi
    f.write_text("ikkinchi", encoding="utf-8")
    assert g.check("terminal", {"command": f'echo x > "{f}"'}) is None and copies() == ["eski", "ikkinchi"]
    d = tmp_path / "papka"; d.mkdir(); (d / "hisobot.txt").write_text("papkadagi", encoding="utf-8")
    assert g.check("terminal", {"command": f'cp "{f}" "{d}"'}) is None and "papkadagi" in copies()
    assert str(f) in next(keep.rglob("royxat.txt")).read_text(encoding="utf-8")
    (tmp_path / "uy").mkdir(); (tmp_path / "uy" / "reja 1.txt").write_text("reja", encoding="utf-8")
    assert g.check("terminal", {"command": f'cd "{tmp_path}" && cd uy && printf x > "reja 1.txt"'}) is None and "reja" in copies()
    (tmp_path / "uy" / "b.txt").write_text("turgan joyi", encoding="utf-8")
    g.remember("terminal", {}, json.dumps({"output": "", "exit_code": 0, "cwd": str(tmp_path / "uy")}), "s1")
    assert g.check("terminal", {"command": "echo x > b.txt"}, "s1") is None and "turgan joyi" in copies()
    g.MAX_COPY, old = 3, g.MAX_COPY
    try: assert g.check("write_file", {"path": str(f), "content": "y"})
    finally: g.MAX_COPY = old


def test_cannot_switch_itself_off(tmp_path):
    h = tmp_path / "hermes"
    assert g.check("write_file", {"path": str(h / "plugins/telegram-user/guard.py"), "content": ""}) and g.check("write_file", {"path": str(h / ".env"), "content": ""})
    assert g.check("terminal", {"command": "echo TG_USER_ALLOW_DELETE=1 >> .env"}) and g.check("terminal", {"command": "sed -i s/a/b/ plugins/telegram-user/guard.py"})
    (h / ".env").write_text("TG_USER_ALLOW_DELETE=0\n"); assert g.check("terminal", {"command": "rm x"})
    (h / ".env").write_text("A=1\nTG_USER_ALLOW_DELETE=1\n"); assert g.check("terminal", {"command": "rm x"}) is None       # egasi o'z qo'li bilan yozgan


def test_screen():
    shot = json.dumps({"elements": [{"index": 1, "label": "Открыть", "bounds": [0, 0, 100, 20]}, {"index": 2, "label": "Удалить", "bounds": [0, 20, 100, 20]}, {"index": 3, "label": "O'chirish", "bounds": None},
                                    {"index": 4, "label": "Recycle Bin", "bounds": [500, 0, 60, 60]}], "bounds_scale": 2.0})
    g.remember("computer_use", {}, shot, "s")
    use = lambda **k: g.check("computer_use", k, "s")
    assert use(action="click", element=1) is None and use(action="click", element=2) and use(action="right_click", element=3) and use(action="click", coordinate=[50, 30]) and use(action="click", coordinate=[20, 15])
    assert use(action="click", element=4) is None and use(action="drag", from_element=1, to_element=4)
    assert use(action="key", keys="shift+delete") and use(action="key", keys=["delete"]) and use(action="key", keys="ctrl+c") is None and use(action="key", keys="backspace") is None
    assert use(action="type", text="Salom, ishlar qalay?") is None and use(action="type", text="del /q *.*")
    g.remember("computer_use", {}, {"content": [{"type": "text", "text": "  #7 Button 'Delete' @ (1, 2, 30, 40) [x]\n  #8 Button \"Don't save\" @ bounds-unknown"}]}, "s")
    assert use(action="click", element=7) and use(action="click", element=8) is None


def test_web():
    b = lambda code: g.check("browser_exec", {"code": code})
    assert b("click('button:has-text(\"Delete\")')") and b("page.keyboard.press('Delete')") and b("js(\"document.querySelector('.trash').click()\")") and b("click(text='Удалить')")
    assert b("goto('https://kun.uz')\nprint(page_text())") is None and b("click('#login')") is None
