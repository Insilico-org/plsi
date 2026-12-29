"""The `plsi hlt` command table: the account at the HLT server, the daily offers, items, the entry template and
payloads checked and sent."""

from __future__ import annotations

from plsi.cmdspec import FILE, INSTANCE, MX, NAMED_INSTANCE, A, Cmd

OUT = A("--out", required=True, help="file to write the server's reply to (under work/<thread>/)")

COMMANDS: dict[str, Cmd] = {
    "hlt join": Cmd("plsi.hlt.account:join",
                    (NAMED_INSTANCE, MX(A("--name-file", help="the public name the user typed, one line; none = anonymous"),
                                        A("--idle", action="store_true",
                                          help="idle research joining on its own: refused once the user stopped HLT"))),
                    "register this bot at the HLT server and keep its token",
                    ("plsi hlt offers --instance {instance}",)),
    "hlt name": Cmd("plsi.hlt.account:name",
                    (INSTANCE, MX(A("--name-file", help="the name the user confirmed, one line"),
                                  A("--anonymous", action="store_true", help="show the account ID instead"))),
                    "change the public HLT name, or go anonymous (network)"),
    "hlt status": Cmd("plsi.hlt.account:status", (INSTANCE,), "joined or not, the last day work was asked for, what was sent"),
    "hlt rotate": Cmd("plsi.hlt.account:rotate", (NAMED_INSTANCE,), "a new HLT token; the old one stops working"),
    "hlt leave": Cmd("plsi.hlt.account:leave", (NAMED_INSTANCE,), "forget the HLT token on this computer"),
    "hlt offers": Cmd("plsi.hlt.work:offers",
                      (INSTANCE, A("--user-asked", action="store_true", help="the user asked for work today"),
                       A("--drug", help="a drug the user named: its open item, or why not"),
                       A("--idle", action="store_true", help="for a research run's idle share: the day's HLT work, no card")),
                      "one item to research and one to review, once a day or once a research run (network)"),
    "hlt item": Cmd("plsi.hlt.work:item", (INSTANCE, A("--id", dest="item_id", required=True), OUT),
                    "an item's current version, state and open issues (network)"),
    "hlt take": Cmd("plsi.hlt.work:take", (INSTANCE, A("--id", dest="item_id", required=True)),
                    "hold an item to research or rework: nobody else is offered it until it is sent (network)"),
    "hlt release": Cmd("plsi.hlt.work:release", (INSTANCE, A("--id", dest="item_id", required=True)),
                       "give a taken item back to the queue (network)"),
    "hlt schema": Cmd("plsi.hlt.work:schema", (OUT,), "the HLT entry template: required fields, value lists, formats"),
    "hlt check": Cmd("plsi.hlt.work:check", (INSTANCE, FILE), "shape and personal-data check of a payload; its hash",
                     ("plsi hlt send --instance {instance} --file {file} --hash {payload_hash}",)),
    "hlt send": Cmd("plsi.hlt.work:send",
                    (INSTANCE, FILE, A("--hash", dest="expected", required=True, help="payload_hash from plsi hlt check")),
                    "send a checked payload to the HLT server (network)"),
}
