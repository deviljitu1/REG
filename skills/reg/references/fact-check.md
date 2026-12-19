# Fact-check

Run this on every post and carousel before planning artwork. Check each factual claim in the headline, body and caption. Write the result to `BRANDS/<SLUG>/Building/<post>/review.md`.

## Brand claims

A claim about the brand itself (what it sells, prices, opening hours, features, results, offers) passes only when:

- it matches a `facts` entry with `confirmed: true` in `brand.json`, or
- the owner gave it in this request (put amounts in the brief's `owner_supplied_amounts`).

Facts marked `confirmed: false` do not count. Ask the owner, or leave the claim out. Never strengthen a fact's wording (for example "sorts messages" must not become "never misses a lead").

## Outside facts (stats, news, laws, platform rules, health or money facts)

- Open the actual source and read the part that supports the claim. A search snippet, a summary or memory is not a source.
- Check the number, the date, the name and the wording. Prefer the original publisher (regulator, official docs, the study itself) over a blog repeating it.
- Mark a claim that only one weak source supports, or that is older than the source's own update date, as a fail.
- Keep the source URL and date in `review.md` and, where the post needs it, in the caption. **Never put source names, citations or URLs on the artwork.**
- Use only links and files the owner gave plus sources you open for this check. Do not paste copyrighted text into posts.

## Result

Return a pass/fail list, one line per claim:

```
PASS  "Cold brew ₹180"  brand fact (confirmed, owner)
PASS  "The FTC says 'ad' or 'sponsored' works"  https://... (checked 2026-12-19)
FAIL  "Our app saves 10 hours a week"  no confirmed fact; ask the owner or remove
```

Every FAIL is fixed (reworded, sourced, confirmed by the owner, or removed) before `prepare_plan.py` runs. `copy_lint.py` catches banned phrases and amounts; it cannot prove a claim is true, so this list is still required.
