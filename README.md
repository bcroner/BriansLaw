# BriansLaw

Legal help for people who can't afford a lawyer, starting with renters facing large
corporate landlords in Orange County, California, and people who need a protective order.

**BriansLaw is a project, not a law firm.** It has no lawyers yet, takes no clients and gives
no legal advice. Everything here is general information about California law, drafted with
software and **not yet reviewed by a lawyer**. Don't promote it to the public until
one has reviewed it.

Need help today? Community Legal Aid SoCal, 714-571-5200. Danger: 911. National Domestic
Violence Hotline: 1-800-799-7233.

## The plan

BriansLaw is for-profit, with the network's profit capped at 20% over cost. It takes no charitable
donations, and every part has to pay its own way.

| Stage | What it does | What it needs |
|---|---|---|
| 1. Self-help | Free information, deadline tools, letter templates, referrals | A California lawyer to review it |
| 2. First firm | Lawyers advise people and prepare small claims cases | The first lawyer-owned local firm, charging low flat fees, with insurance |
| 3. Local firms | Represent people in court under the BriansLaw name | Firms owned by lawyers licensed in each state |

[docs/FIRM.md](docs/FIRM.md) explains why the order matters and what you can and can't do at each stage.

## What's here

- `site/`: the self-help page. Open `site/index.html`. Nothing typed is sent or saved.
- `app/`: draft 1.0 of the firm and network offices. [docs/SOFTWARE.md](docs/SOFTWARE.md) explains it.
- `nomgr_bridge/`: asks NOMGR whether a payment may clear
- `docs/FIRM.md`: how a nonlawyer founder can lawfully start this
- `docs/FRANCHISE.md`: the founder's network company and the lawyer-owned local firms
- `docs/LAWYER-QUESTIONS.md`: what to ask at the first two consultations
- `docs/LANDLORD.md`: how renters win against a large landlord
- `docs/PROTECTIVE-ORDERS.md`: boundaries with an ex, and which order fits
- `docs/SOURCES.md`: where each rule came from, and what still needs checking
- `templates/`: letters a renter can fill in and send

## Run the software

You need Python 3.12+, Node 22+ and a C++17 compiler (on a Mac, `xcode-select --install`).

    make setup
    make demo
    make run-firm       # http://localhost:8001, sign in as ana (lawyer) or sam (staff)
    make run-network    # http://localhost:8002, sign in as founder

The demo password is `brianslaw-demo`. The people are invented and the gold is pretend. `make test` runs every test.
If you cloned without `--recurse-submodules`, `make setup` fetches NOMGR for you.

## Privacy

This repository is public. Never put a real person's name, address or case facts in it.

## License

GNU Affero General Public License v3, the same as NOMGR, whose code this links. See `LICENSE`.
