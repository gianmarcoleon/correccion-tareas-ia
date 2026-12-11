"""
How the anonymizer finds a submission's seminar group from the students named in its file name.

    python -I tests/test_nombres.py

The roster is invented. Two surnames are shared across groups (Quirós, Céfiro), as real rosters
have them. Exits with 1 if any case fails.
"""
import os
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import anonymize_submissions as a

roster = [("Ada", "Quirós Brisa", "S301 G4"), ("Nélida", "Zarzal Ondarra", "S301 G4"),
          ("Oriol", "Céfiro Musgo", "S301 G4"), ("Telmo", "Fenoll Arcilla", "S302 G1"),
          ("Ilse", "Quirós Marea", "S302 G1"), ("Bruno", "Céfiro Lirio", "S302 G1")]
students = [{t for t in a.tokens(n + " " + s) if t not in a.PARTICLES and len(t) >= 2} for n, s, _ in roster]
groups = [g for *_, g in roster]
nfd = lambda s: unicodedata.normalize("NFD", s)

cases = [("two students, with separators", "Ada_Quiros_Nelida_Zarzal.pdf", "S301 G4"),
         ("run together (CamelCase)", "AdaQuirósNélidaZarzal.pdf", "S301 G4"),
         ("run together, NFD name as macOS stores it", nfd("AdaQuirósNélidaZarzal.pdf"), "S301 G4"),
         ("one surname per student", "Brisa_Ondarra_Musgo.pdf", "S301 G4"),
         ("a single surname: not enough", "Brisa_homework6.pdf", ""),
         ("shared surnames (Quirós/Céfiro): do not count", "Quiros_Cefiro.pdf", ""),
         ("tie between groups: no decision", "Brisa_Fenoll.pdf", ""),
         ("no names", "Homework6_final.pdf", "")]


def main():
    ok = True
    for what, f, want in cases:
        g, bn, bl, n = a.group_of("/nonexistent/" + f, students, groups)
        r = "ok" if bn == want else "FAIL"
        ok &= bn == want
        print("%-46s by names=%-8s n=%d  %s" % (what, bn or "-", n, r))
    print("ALL OK" if ok else "FAILURES")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
