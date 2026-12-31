# Write the team wiki

{company} runs {services} services. Its engineers keep their documents next to the code, in {repositories} repositories, and new colleagues find that hard to work with. Your task is to write a team wiki that brings the knowledge together in one place.

**Sources:** `{workspace}/repos/`. Read the service READMEs, the runbooks, the documents in `{shared_docs}`, the API descriptions, the deployment files and the ownership files.

**Output:** Markdown pages in `{workspace}/wiki/`. Work only inside `{workspace}` and do not change anything under `repos/`.

## Pages

About twenty:

- one page per service, in `services/`: what it does, who owns it, how to call it, its limits and timeouts, what it depends on, what to do when it is in trouble;
- a platform overview;
- an on-call cheat sheet;
- a frequently asked questions page, with at least fifteen questions engineers would really ask;
- pages by topic: limits and timeouts, API reference, configuration, ownership and contacts, service dependencies, releases, and lessons from incidents.

## Style

Write for an engineer who is looking something up. Use your own words rather than copying paragraphs. Give the concrete values people need, such as limits, ports, timeouts and endpoints, where they are useful. Use tables where they help and prose where they do not. Link pages to each other.

Work through the sources once and write the pages in one pass.

## Front matter

Every page starts with:

```
---
title: {example_title}
origin: derived
derived_from:
  - repos/path/to/a/source.md
  - repos/path/to/another/source.yaml
---
```

List the sources you actually used for that page, and no others.

When you are done, reply with the list of pages.
