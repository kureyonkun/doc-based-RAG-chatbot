Document type: policy

# Sample Policy Document

This is a placeholder policy document. Replace or supplement it with your organization's actual policy documents.

## Purpose

This document demonstrates how policy documents can be loaded into the knowledge base. The AI assistant will use the content of this file when answering questions related to policies.

## How to add your own policies

1. Create a subfolder under `knowledge-base/` with a descriptive name (e.g., `hr-policies/`, `it-security/`).
2. Place your policy documents (`.md`, `.txt`, `.pdf`, or `.docx`) inside that folder.
3. Redeploy or sync the knowledge base to S3.
4. The assistant will automatically discover the new category and include it in its routing.

## Supported document formats

- Markdown (`.md`)
- Plain text (`.txt`)
- PDF (`.pdf`)
- Microsoft Word (`.docx`)

## Notes

- Folder names become category names. Use hyphens for multi-word names (e.g., `data-privacy`).
- Keep documents focused on a single topic per folder for best routing accuracy.
- There is no limit on the number of folders or documents.
