# Day 2 — Legal & Ethical Rules: Scope, Consent, and Authorization
**Date:** 2027-01-02 (IST)  
**Phase:** Phase 0: Setup & Ground Rules

Before touching a single scanning tool, I spent today on the boring-sounding part that actually keeps people out of prison: permission. Honestly, I used to think "ethical hacking" just meant "don't steal money," which is way off.

### What actually makes a test legal
Authorization isn't a vibe—it's a signed piece of paper (Rules of Engagement) stating exact IP ranges, domains, testing hours, and what is strictly off-limits. If a client pays me to test `app.example.com` and I wander over to `mail.example.com` just out of curiosity, I'm already out of scope and breaking the law.

### Hacker vs. criminal mindset
The tools are often identical. The difference is consent, intent, and boundaries:
- **Authorized:** Written scope, careful logging, stopping when something looks fragile, reporting findings so they get fixed.
- **Unauthorized:** Guessing passwords on a random site "just to see," poking a neighbor's Wi-Fi, or bragging about a leaked page online.

**Takeaway:** A solid rule I'm sticking to from Day 2 onward: if I don't own the machine or have a signed contract/bug-bounty scope covering it, I don't even run `ping` on it against real targets. That's what home labs and TryHackMe are for.
