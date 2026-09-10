# Apply the new color scheme

## Changes
- Set the app background to `#F5F5F7`, primary text to `#1D1D1F`, and muted text/details to `#AAAAAA` through the shared color system.
- Set primary actions, active controls, links, focus rings, and selected states to `#007AFF` with accessible light button text.
- Replace the current red-tinted gradients, glows, and decorative background tones with restrained blue and neutral equivalents.
- Update leftover translucent white hover states so controls remain visible and consistent on the light background.

## Validation
- Check the main feed and representative account, search, property, and dialog screens at desktop and mobile widths.
- Confirm text contrast, selected states, and button labels remain clear without layout regressions.

## Technical details
- Make the palette change centrally in the semantic theme tokens, preserving existing component behavior.
- Adjust only presentation classes that bypass those tokens; no data, authentication, or workflow changes.
