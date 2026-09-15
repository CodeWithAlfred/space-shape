# User-friendly empty and error states

## Changes
- Create shared empty, error, and missing-page designs using the current neutral and blue palette.
- Apply them to router-level safeguards and existing screens that currently show plain empty messages.
- Keep actions contextual, such as retrying, returning home, searching properties, or creating a collection.

## Validation
- Verify unknown URLs and representative empty screens on desktop and mobile.
- Confirm fallback actions work and no content overlaps or loses contrast.

## Technical details
- Use semantic theme tokens and existing design-system controls.
- Ensure the root not-found boundary and router default error boundary are configured.
