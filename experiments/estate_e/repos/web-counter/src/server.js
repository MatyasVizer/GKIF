import config from 'config';
import express from 'express';

// The public web pages, where builders look for a machine and ask to hire it.

export const timeLimit = config.get('backend.backend_reply_timeout_sec') * 1000;
export const retries = config.get('backend.retries');

export const tooLate = (page, elapsed) =>
  new Error(`backend_reply_timed_out: page ${page} was sent without data, stopped after ${elapsed}`);

export const refused = (enquiry, town) =>
  new Error(`enquiry_outside_area: enquiry ${enquiry} comes from ${town}, which no depot serves`);

const app = express();
app.post('/v1/hire-enquiries', (req, res) => res.sendStatus(201));
app.get('/v1/hire-enquiries/:enquiryId', (req, res) => res.sendStatus(200));
app.get('/up', (req, res) => res.send('up'));
app.listen(config.get('port'));
