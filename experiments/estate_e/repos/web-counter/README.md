# Web counter

The public web pages, where builders look for a machine and ask to hire it.

This is version 17.2.0 of web-counter. Web Engineering looks after it, and depots who want a text changed write to the editors.

## Start it on your own machine

```sh
npm install
NODE_ENV=staging npm start
```

Then open port 3905. The settings of both environments are in `config/`.

## Behind the pages

To fill a page, web-counter needs hire-desk and price-list. When a call fails, web-counter retries up to two times and then reports the failure.

The time limit of web-counter is 11 seconds in production and 17 seconds in staging. After that the page is sent with the gaps left open. `backend_reply_timeout_sec` holds the number.

## Requests of the browser

- `POST /v1/hire-enquiries` is sent by the form "I want this one"
- `GET /v1/hire-enquiries/{enquiryId}` fills the page "My enquiry"

## Where it runs

On Cloud Run, unlike all our other programs, so that a rush of visitors in spring stays outside the head office. The files are in `run/`.

Most visitors stand on a building site with a telephone in one glove. Buttons are big for that reason.
