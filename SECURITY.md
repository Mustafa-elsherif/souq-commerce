# Security

Report a problem privately through **Security → Report a vulnerability** on this repository.

- **Pinned data.** The source file is downloaded only from a fixed commit of a public GitHub copy, read up to 64 MB, and refused unless its SHA-256 matches. The Parquet file made from it records that hash, and a file without it is refused.
- **Parsing R data safely.** The source is an R data file, read by the `rdata` package, which parses the format without running R or any code inside the file.
- **A locked database.** The lines are loaded into an in-memory DuckDB, after which access to other files and the network is switched off and the setting is locked. A test proves it.
- **No code in model files.** Nothing is pickled or unpickled. The probability models are refitted in a second from the data; the trees are retrained.
- **A static page.** The dashboard loads one JSON file from its own site under a content policy that blocks other scripts, styles and connections. All text, including product names from the data, is inserted as text, never as markup. The address only selects a customer from the listed ones.
- **Customers.** The dataset's customer numbers are the shop's own anonymous identifiers; there are no names, addresses or payment details.
