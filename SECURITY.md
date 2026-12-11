# Security policy

This is a single-operator research application. The public Vercel deployment
exposes observation and read-only IBM status. Persistent runtime writes require
a bearer operator token, explicit allowed origins and HTTPS when remote.

Never submit API keys, tokens, database URLs, private recordings or audit data
containing private subject information in a public issue. Use GitHub private
vulnerability reporting if enabled, or contact the repository owner privately
through their GitHub profile. Rotate any exposed credential at its provider.

Security-sensitive surfaces include quantum provenance, bit ownership, event
integrity, model loading, imported pose, media paths and operator authentication.
Checksums are integrity tools, not independent signatures or hardware attestations.
Models use hash-checked weights-only loading. Production requires PostgreSQL and
a current Alembic schema. See docs/DEPLOYMENT.md for backup and recovery boundaries.
