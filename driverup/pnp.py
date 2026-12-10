"""Windows'ning o'z vositalari: expand va pnputil."""

from dataclasses import dataclass
from pathlib import Path

from .system import CommandError, run


@dataclass
class InstallResult:
    ok: bool
    reboot: bool
    message: str


def extract_cab(cab, target):
    Path(target).mkdir(parents=True, exist_ok=True)
    result = run(["expand", "-F:*", str(cab), str(target)])
    if result.returncode != 0:
        raise CommandError(f"{Path(cab).name} ochilmadi: {result.stdout.strip()[-200:]}")


def extract_folder(folder):
    """Papkadagi barcha .cab fayllarni folder/INF ga ochadi. [(nom, xato yoki None)]."""
    results = []
    for cab in sorted(Path(folder).glob("*.cab")):
        try:
            extract_cab(cab, Path(folder) / "INF" / cab.stem)
            results.append((cab.name, None))
        except (CommandError, OSError) as error:
            results.append((cab.name, str(error)))
    return results


def interpret_install(code, output):
    """pnputil qaytargan kodni odam tushunadigan natijaga aylantiradi."""
    if code == 0:
        return InstallResult(True, False, "Drayverlar o'rnatildi.")
    if code in (1641, 3010):
        return InstallResult(True, True, "Drayverlar o'rnatildi. Kompyuterni qayta yuklang.")
    if code == 259:
        return InstallResult(True, False, "O'rnatadigan narsa yo'q: mos qurilma topilmadi yoki drayver allaqachon yangi.")
    if code == 5:
        return InstallResult(False, False, "Ruxsat yo'q: dasturni administrator sifatida oching.")
    tail = " ".join(output.split())[-300:]
    return InstallResult(False, False, f"pnputil xatosi ({code}): {tail}")


def install_folder(folder):
    """Papka va ichki papkalardagi barcha .inf drayverlarni o'rnatadi."""
    folder = Path(folder)
    if next(folder.rglob("*.inf"), None) is None:
        return InstallResult(False, False, "Papkada .inf fayl topilmadi.")
    result = run(["pnputil", "/add-driver", str(folder / "*.inf"), "/subdirs", "/install"])
    return interpret_install(result.returncode, result.stdout)


def export_drivers(target):
    """Uchinchi tomon drayverlarini target papkasiga ko'chiradi; .inf sonini qaytaradi."""
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    result = run(["pnputil", "/export-driver", "*", str(target)])
    if result.returncode != 0:
        raise CommandError(interpret_install(result.returncode, result.stdout).message)
    return sum(1 for _ in target.rglob("*.inf"))
