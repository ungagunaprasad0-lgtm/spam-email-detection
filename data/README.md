# Dataset

Run `python -m src.data_collection` from the repository root to download and normalize four archives from the [Apache SpamAssassin public corpus](https://spamassassin.apache.org/old/publiccorpus/). Source URLs and downloaded SHA-256 hashes are recorded in `processed/emails.manifest.json`.

The importer reads MIME subject and body, prefers plain text over HTML, skips attachments and excludes routing and spam-filter headers. It normalizes labels, removes empty content and normalized duplicates, and discards conflicting labels before any split. Exact normalized duplicates are removed; near-duplicates and shared threads may remain.

To import your own dataset:

```sh
python -m src.data_collection --csv path/to/source.csv
```

CSV columns must be `text,label`. Labels: `ham`/`spam`, `legitimate`/`spam`, or `0`/`1`. Include at least ten distinct usable messages per class; a credible evaluation requires substantially more varied data. For generic CSV imports, provide subject plus decoded body, not raw MIME or filter-generated headers.

The corpus is historical, predominantly English, and does not establish performance on current phishing or modern inboxes. Copyright remains with original message senders; see the [corpus terms](https://spamassassin.apache.org/old/publiccorpus/readme.html). Never send corpus messages through live mail systems. Downloaded and processed messages are excluded from Git; this repository does not redistribute them.
