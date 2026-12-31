yarrick
=======

yarrick decides which fitter visits which address and in what order. It plans the next day during the evening and makes small repairs to the plan while the day is running.

| Port | Release | Crew | Requests per minute | Largest body |
|---|---|---|---|---|
| 9310 | 2.9.3 | crew-thimble | 360 | 5 MiB |

New ones come in through

    POST /api/v2/field-visits

and can be looked up with

    GET /api/v2/field-visits/{visit_id}/plan

To call one off, use

    DELETE /api/v2/field-visits/{visit_id}

yarrick calls fenwright and mossop.

A visit that has been announced to a member is never moved by the planner. Only a person can do that, which is why the plan sometimes looks foolish.
