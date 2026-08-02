#!/usr/bin/env bash
# Rename the "shop" Frappe app to "neotec" in place.
# Run against a throwaway clone / fresh site first — doctype `module` field
# renames are the risky part and are not safely reversible on a live site.
#
# Usage: rename_to_neotec.sh /path/to/apps/shop

set -euo pipefail
APP_DIR="${1:?usage: rename_to_neotec.sh /path/to/apps/shop}"
cd "$APP_DIR"

echo "1/5  Renaming the python package directory..."
git mv shop neotec

echo "2/5  Renaming module folders that carry the app name..."
# e.g. shop/shop/doctype/shop_settings -> neotec/neotec/doctype/...
# only touches directories, doctype json 'module' fields are handled in step 4
find neotec -depth -type d -iname 'shop*' | while read -r dir; do
  new="$(dirname "$dir")/$(basename "$dir" | sed 's/shop/neotec/Ig')"
  [ "$dir" != "$new" ] && git mv "$dir" "$new"
done

echo "3/5  Text substitution across source (case-preserving: Shop->Neotec, shop->neotec, SHOP->NEOTEC)..."
grep -rlZ --include='*.py' --include='*.js' --include='*.ts' --include='*.vue' \
  --include='*.json' --include='*.md' --include='*.html' --include='*.toml' \
  -e 'shop' -e 'Shop' -e 'SHOP' . \
  | xargs -0 sed -i \
      -e 's/\bShop\b/Neotec/g' \
      -e 's/\bshop\b/neotec/g' \
      -e 's/\bSHOP\b/NEOTEC/g'

echo "4/5  Fixing doctype JSON 'module' fields explicitly (sed above is name-scoped, doctype json needs a value check)..."
find neotec -name '*.json' -path '*doctype*' -exec \
  sed -i 's/"module": *"Neotec"/"module": "Neotec"/' {} \;

echo "5/5  Renaming logo asset and frontend package..."
[ -f neotec/public/shop-logo.svg ] && git mv neotec/public/shop-logo.svg neotec/public/neotec-logo.svg || true
[ -f frontend/public/shop-logo.svg ] && git mv frontend/public/shop-logo.svg frontend/public/neotec-logo.svg || true

cat <<'EOF'

Done with the mechanical pass. Now do by hand:
  - Replace the actual logo artwork (svg above is just renamed, not redrawn)
  - Search for any remaining literal "Shop"/"shop" the regexes missed inside
    long copy strings (onboarding text, empty-state copy) and reword them —
    a blind rename can produce grammatically odd sentences
  - Re-run the Playwright suite; it pins some copy strings per docs/theming.md
  - pyproject.toml [project].name and hooks.py app_name/app_title (see the
    hooks.py in this design pack for the target state)
EOF
