# Genesis · __PROJECT_NAME__

## Overview
An editorial precision interface. The aesthetic is quietly confident — bold display typography, generous spacing, and gallery-frame card surfaces. The mood is professional and modern without being sterile. High information density balanced by breathing room.

This file is the visual contract for `__PROJECT_NAME__`. Coding agent follows it when filling `frontend/`.

## Colors
- **Primary** (#6366F1): CTAs, active states, links, focus rings, interactive highlights — indigo
- **Primary Hover** (#4F46E5): Darker indigo for hover states on primary elements
- **Neutral** (#9C9C9C): Muted text, placeholders, timestamps, disabled states
- **Background** (#FAFAFA): Page background, light warm gray
- **Surface** (#FFFFFF): Cards, panels, modals, nav backdrop
- **Text Primary** (#0A0A0A): Headings, body text, primary labels — near-black
- **Text Secondary** (#6B6B6B): Descriptions, metadata, secondary labels
- **Border** (#E8E8EC): Card borders, dividers, input borders — subtle and recessive
- **Success** (#10B981): Confirmations, positive indicators
- **Warning** (#F59E0B): Pending states, caution banners
- **Error** (#EF4444): Destructive actions, validation errors

## Typography
- **Display Font**: General Sans — loaded from Fontshare
- **Body Font**: DM Sans — loaded from Google Fonts
- **Code Font**: JetBrains Mono — loaded from Google Fonts

Display and heading text uses General Sans at bold weight with tight letter spacing (-0.03em to -0.04em). Body and UI text uses DM Sans at regular and medium weights. Code blocks, API keys, and CLI commands use JetBrains Mono.

Type scale: Display 72px, Headline 60px, Section heading 32px, Subhead 24px, Body 15px, Small 13px, Caption 12px, Overline 11px uppercase.

## Elevation
Minimal shadows. Cards rest flat with a 1px border and gain a subtle shadow on hover (0 8px 30px rgba(0,0,0,0.08)) combined with a -2px vertical lift. Primary buttons gain a tinted glow on hover (0 4px 12px rgba(99,102,241,0.35)). The nav uses backdrop-blur. Focus states use a 3px indigo ring (0 0 0 3px rgba(99,102,241,0.12)).

## Components
- **Buttons**: Primary uses indigo fill with white text, 6px radius, medium weight. Secondary uses transparent bg with 1px border. Ghost has no border. Destructive uses red text with red border. All buttons shift up 1px on hover. Sizes: small (32px), medium (38px), large (44px).
- **Cards**: White surface, 1px subtle border, 12px radius. Hover lifts 2px. Transition 200ms.
- **Inputs**: 1px subtle border, surface background, 6px radius, 10px vertical and 14px horizontal padding, 14px font size. Focus: border turns indigo with a 3px rgba ring.
- **Chips**: Pill shape. Active state: indigo background with white text. Status chips use semantic colors.
- **Navigation**: Sticky top nav with backdrop-blur, 56px height, 1px bottom border.

## Spacing
- Base unit: 4px
- Scale: 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96px
- Container max width: 1280px with 24px horizontal padding

## Border Radius
- 4px: Tags, chips, badges
- 6px: Buttons, inputs, selects
- 8px: Panels, dropdowns
- 12px: Cards
- 9999px: Avatars, status dots, pill badges

## Do's and Don'ts
- Do use indigo (#6366F1) only for interactive elements — never for decoration or static text
- Do maintain the 4px spacing grid
- Do use General Sans for headings and DM Sans for body — never swap them
- Do keep cards at 12px radius and buttons/inputs at 6px
- Don't use pure black (#000000) for text — use the defined palette
- Don't add decorative gradients or illustrations — the interactive dot grid is the only decorative element
- Don't use shadows on static elements
- Don't place more than one primary (filled indigo) button in the same view section
