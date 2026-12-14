BEGIN;

DELETE FROM document_chunks
WHERE document_id IN (85, 115, 116, 117);

DELETE FROM document_roles
WHERE document_id IN (85, 115, 116, 117);

DELETE FROM documents
WHERE id IN (85, 115, 116, 117)
  AND source = 'confluence';

COMMIT;