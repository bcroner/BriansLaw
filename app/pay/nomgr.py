"""Ask NOMGR whether a payment may clear. See nomgr_bridge/bridge.cpp for the protocol."""

import logging
import subprocess
from dataclasses import dataclass

from django.conf import settings

log = logging.getLogger(__name__)


class NomgrUnavailable(Exception):
    """NOMGR gave no answer. No payment may go through without one."""


@dataclass(frozen=True)
class Verdict:
    clear: bool
    stage: str = ""
    shortfall: int = 0

    @property
    def message(self):
        return {
            "": "",
            "structural": "NOMGR does not allow this trade.",
            "vault": "The bank's vault cannot cover this payment.",
            "account": f"The account is short by {self.shortfall:,} mg of gold.",
        }[self.stage]


def check(offer_id, milligrams, vault_mg, account_mg, payer, payer_is_person, payee):
    request = "\n".join(
        [
            f"offer {offer_id} {milligrams}",
            f"vault {vault_mg}",
            f"account {account_mg}",
            f"participant {payer} {int(payer_is_person)}",
            f"participant {payee} 0",
            f"offering {payer}",
            f"require {payee}",
            "end\n",
        ]
    )
    try:
        done = subprocess.run(
            [settings.NOMGR_BRIDGE], input=request, capture_output=True, text=True, timeout=10, check=True
        )
        words = done.stdout.split()
        if words == ["clear"]:
            return Verdict(True)
        if words == ["refused", "structural"]:
            return Verdict(False, "structural")
        if len(words) == 3 and words[0] == "refused" and words[1] in ("vault", "account"):
            return Verdict(False, words[1], int(words[2]))
        raise ValueError(f"unexpected answer {done.stdout!r}")
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        log.error("NOMGR check failed: %s", error)
        raise NomgrUnavailable("Payments are paused because NOMGR is not answering. Nothing was charged.") from error
