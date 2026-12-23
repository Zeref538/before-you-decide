"""Scam emails: what 12,864 caught scam emails look like, and which checks they pass. Source: Phishing Pot."""
import json, re, statistics
from collections import Counter
from common import Out, RAW

# Real addresses of the 13 brands whose names showed up most.
REAL = {
    # outlook.com is left out on purpose: anyone can open a free address there
    "Microsoft": ("microsoft.com", "microsoftonline.com", "office.com"),
    "Bradesco": ("bradesco.com.br", "bradesco.com", "bradescocartoes.com.br"),
    "McAfee": ("mcafee.com",), "Amazon": ("amazon.com", "amazon.de", "amazon.co.uk"), "Netflix": ("netflix.com",),
    "MetaMask": ("metamask.io", "consensys.net"), "DHL": ("dhl.com", "dhl.de"),
    "Facebook": ("facebook.com", "facebookmail.com", "meta.com"), "PayPal": ("paypal.com",),
    "Norton": ("norton.com", "nortonlifelock.com"), "Costco": ("costco.com",), "FedEx": ("fedex.com",),
    "Lowe's": ("lowes.com",),
}
FREE = ("gmail.com", "outlook.com", "hotmail.com", "yahoo.com", "icloud.com")
THEMES = {"prize": "Prize or reward", "urgent": "Act now", "account": "Problem with your account", "crypto": "Crypto wallet",
          "payment": "Payment or bill", "delivery": "Parcel delivery", "storage": "Storage is full"}
YEARS = ("2023", "2024", "2025", "2026")


def year(mail):
    return (re.findall(r"\b(20[12]\d)\b", mail["date"]) + ["?"])[0]


def passes(mail):
    return [mail["spf"], mail["dkim"], mail["dmarc"]].count("pass")


def checked(mail):
    return bool(mail["spf"] or mail["dkim"] or mail["dmarc"])


def is_real(domain, brand):
    """True for the brand's own address and anything under it, such as mail.paypal.com. paypal.com.evil.net is not."""
    return any(domain == d or domain.endswith("." + d) for d in REAL[brand])


def brands_in(name):
    return [b for b in REAL if re.search(r"\b" + b.lower().replace("lowe's", "lowe'?s") + r"\b", (name or "").lower())]


def sender_type(domain):
    if domain.endswith("onmicrosoft.com"):
        return "Microsoft starter address"
    return "Free email address" if domain in FREE else "Another address"


def pct(part, whole):
    return round(100 * part / whole, 1)


def main():
    mails = [json.loads(line) for line in open(RAW / "email" / "h2.jsonl", encoding="utf-8")]
    out = Out("scam-emails")
    by_year = {y: [m for m in mails if year(m) == y] for y in YEARS}

    rows = []
    for y, group in by_year.items():
        seen = [m for m in group if checked(m)]
        for label, need in (("Passed at least one", 1), ("Passed all three", 3)):
            hits = sum(passes(m) >= need for m in seen)
            rows.append([int(y), label, len(seen), pct(hits, len(seen))])
            out.number(f"{'one' if need == 1 else 'all'}_pass_{y}", rows[-1][3], len(seen), "%")
    out.table("checks_by_year", ["year", "result", "emails", "pct"], rows)

    rows = []
    for y, group in by_year.items():
        known = [m for m in group if m["fd"]]
        count = Counter(sender_type(m["fd"]) for m in known)
        for kind in ("Another address", "Microsoft starter address", "Free email address"):
            rows.append([int(y), kind, len(known), pct(count[kind], len(known))])
        out.number(f"starter_{y}", pct(count["Microsoft starter address"], len(known)), len(known), "%")
        out.number(f"free_{y}", pct(count["Free email address"], len(known)), len(known), "%")
    out.table("sender_types", ["year", "sender", "emails", "pct"], rows)

    named = [(b, m) for m in mails if m["fd"] for b in brands_in(m["name"])]
    rows = []
    for brand in REAL:
        group = [m for b, m in named if b == brand]
        fake = sum(not is_real(m["fd"], brand) for m in group)
        rows.append([brand, len(group), fake, pct(fake, len(group)), ", ".join(REAL[brand])])
    rows.sort(key=lambda r: -r[1])
    out.table("brands", ["brand", "emails", "fake_address", "fake_address_pct", "real_addresses"], rows)
    fake = sum(r[2] for r in rows)
    out.number("brand_fake", pct(fake, len(named)), len(named), "%")
    out.number("brand_real", round(100 - pct(fake, len(named)), 1), len(named), "%")
    tricked = [m for b, m in named if is_real(m["fd"], b)]
    out.number("brand_real_all_pass", pct(sum(passes(m) == 3 for m in tricked), len(tricked)), len(tricked), "%")

    rows = []
    for key, label in THEMES.items():
        for y, group in by_year.items():
            rows.append([label, int(y), len(group), pct(sum(key in m["w"] for m in group), len(group))])
        out.number(f"theme_{key}_2026", rows[-1][3], rows[-1][2], "%")
    out.table("themes", ["theme", "year", "emails", "pct"], rows)

    rows = []
    for y, group in by_year.items():
        rows.append([int(y), "Has a link", len(group), pct(sum(m["nl"] > 0 for m in group), len(group))])
        rows.append([int(y), "Has a file", len(group), pct(sum(bool(m["att"]) for m in group), len(group))])
    out.table("link_or_file", ["year", "what", "emails", "pct"], rows)
    out.number("link_2026", rows[-2][3], rows[-2][2], "%")
    out.number("file_2026", rows[-1][3], rows[-1][2], "%")

    new = [m for m in by_year["2026"] if m["fd"] and m["rd"]]
    out.number("reply_elsewhere_2026", pct(sum(m["rd"] != m["fd"] for m in new), len(new)), len(new), "%")
    out.number("links_middle_2026", statistics.median(m["nl"] for m in by_year["2026"]), len(by_year["2026"]))
    out.number("emails", len(mails))
    out.number("emails_2026", len(by_year["2026"]))
    out.save()


if __name__ == "__main__":
    main()
