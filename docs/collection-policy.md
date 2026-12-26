# Collection policy

## Included repositories

Include repositories that:

- have an explicit OSI-approved permissive license in GitHub metadata;
- are actively maintained or technically significant;
- contain source code relevant to the corpus; and
- can be reproduced from an exact commit SHA.

## Excluded content

Exclude or skip:

- repositories or files without confirmed license metadata;
- binaries and generated assets;
- vendored dependencies and submodules;
- lockfiles and package-manager caches;
- test fixture secrets, private keys, credentials, and personal data;
- files larger than the configured limit; and
- exact duplicate content after SHA-256 hashing.

## Provenance

Every output record must preserve:

- upstream repository and commit SHA;
- repository-relative path;
- source URL;
- license SPDX identifier;
- content SHA-256; and
- collection timestamp.

## Distribution

Before publishing collected code, review the upstream license of each repository and the applicable sharing terms. Preserve upstream notices and do not represent third-party code as newly authored by the project.
