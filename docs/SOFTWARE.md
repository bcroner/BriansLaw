# Software, draft 1.0

Django, written so that a mistake is hard to make. Not ready for real clients. See the list at the end.

## Two systems, not one

| | Firm office | Network office |
|---|---|---|
| **Run by** | Each lawyer-owned firm, on its own server | The network company |
| **Holds** | Intakes, conflict checks, matters, deadlines, notes, client bills | Firms, license checks, budgets, network fees, pass or fail reports |
| **Client information** | Yes | **None. The tables don't exist there.** |

Both come from `app/`. `BRIANSLAW_SIDE` picks which one runs, and each has its own database. The only thing
that passes between them is a small file with three pass or fail answers. A person downloads it and sends
it, and the network refuses a file with anything extra in it.

## Rules the software enforces

| Rule from the plan | How |
|---|---|
| Check conflicts before hearing the story | An intake has no place for the story until a lawyer clears it |
| Only lawyers make legal decisions | Clearing, accepting and billing need a license check less than 90 days old |
| Keep files inside the team | Others get "not found". Every opening is logged. |
| No contingency fee in restraining order or family cases | Refused |
| Don't hold unearned client money | Bills are only for finished work |
| Network fee is cost plus 20%, equal for every firm | Worked out from the budget, rounded down, then locked for the year |
| Founder's pay is visible | The fee can't be set without it |
| Extra profit goes back | Closing the year works out an equal credit |
| No offers before a franchise lawyer clears them | No firm can join until the clearance is recorded |
| Grow only after two passing quarters | Joining is blocked, with the reason shown |
| Firms can leave freely | One button, no approval |

## NOMGR

Prices are in milligrams of gold. `nomgr_bridge/` links NOMGR's own source and asks its `check_trade()` whether
each payment may clear. It began as YouBeware's bridge. If NOMGR doesn't answer, nothing is charged.

NOMGR decides on trades but doesn't move gold, so a bank has to. `app/pay/bank.py` has the three methods a
bank needs. The demo uses a pretend one. BriansBank could plug in there, set with `BRIANSLAW_BANK`.
Without a real bank, payment stays off outside the demo.

**Ask the ethics lawyer** about taking fees in gold, how to state gold prices so clients understand them,
and where money paid ahead must be kept. BriansLaw never holds a client's balance, on purpose.

## Set up a real firm or network (later)

    export BRIANSLAW_SIDE=firm BRIANSLAW_SECRET_KEY=... BRIANSLAW_HOSTS=office.example.com
    python app/manage.py migrate
    python app/manage.py setup_firm ana --full-name "Ana Example" --bar-number 000000 --firm-name "Example Law" --nomgr-id 2001

`setup_firm` also adds members. `record_license_check` renews a lawyer's check. On the network side, use `setup_network`.

## Before real clients

- [ ] Lawyers review the workflow, the wording and record-keeping duties
- [ ] Two-step sign-in, and a limit on wrong passwords
- [ ] Encrypted disks and backups, with a restore tested
- [ ] PostgreSQL instead of SQLite
- [ ] An outside security review
- [ ] File uploads, with virus scanning
- [ ] A real NOMGR bank, tested with small amounts
- [ ] Reminders for deadlines. Today they only show on the home page.
- [ ] Letting a lawyer remove someone from a file, or close a matter
