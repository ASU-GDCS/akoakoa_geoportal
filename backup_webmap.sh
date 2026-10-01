#!/usr/bin/env bash

ITEM_ID="4c4ad2303aef4014b3ce6da2e70c0ef8"
DATA_FILE="akoakoa_webmap_data.json"
DESC_FILE="akoakoa_webmap_description.json"

# Generate temporary files
TEMP_DATA=$(mktemp)
TEMP_DESC=$(mktemp)
RAW_TEMP=$(mktemp)

# Guarantee cleanup of temporary files on script exit, error, or interruption
trap 'rm -f "$TEMP_DATA" "$TEMP_DESC" "$RAW_TEMP"' EXIT

CHANGES_DETECTED=false

# Function to fetch, handle errors, and normalize JSON
fetch_and_validate() {
  local url="$1"
  local temp_out="$2"
  local name="$3"

  # Fetch payload to RAW_TEMP and capture the HTTP status code
  local http_status
  http_status=$(curl -s -w "%{http_code}" -o "$RAW_TEMP" "$url")

  # 1. Check for standard network/HTTP errors
  if [ "$http_status" -ne 200 ]; then
    echo "Error: HTTP request failed for $name (Status: $http_status)" >&2
    return 1
  fi

  # 2. Check for ArcGIS-specific payload errors (ArcGIS often returns 200 OK for API failures)
  if jq -e '.error' "$RAW_TEMP" >/dev/null 2>&1; then
    echo "Error: ArcGIS API returned a failure for $name:" >&2
    jq -c '.error' "$RAW_TEMP" >&2
    return 1
  fi

  # 3. Normalize JSON formatting through jq
  # This prevents false-positive checksum mismatches caused by random whitespace changes from the API
  if ! jq '.' "$RAW_TEMP" >"$temp_out"; then
    echo "Error: Invalid or malformed JSON received for $name." >&2
    return 1
  fi

  return 0
}

echo "Checking ArcGIS Online for updates..."

# Process the Web Map Data
if fetch_and_validate "https://www.arcgis.com/sharing/rest/content/items/${ITEM_ID}/data?f=json" "$TEMP_DATA" "$DATA_FILE"; then
  # Compare files byte-by-byte. If $DATA_FILE is missing or doesn't match the temp file, update it.
  if [ ! -f "$DATA_FILE" ] || ! cmp -s "$DATA_FILE" "$TEMP_DATA"; then
    echo " - Change detected: Updating $DATA_FILE"
    cp "$TEMP_DATA" "$DATA_FILE"
    CHANGES_DETECTED=true
  fi
fi

# Process the Web Map Description/Metadata
if fetch_and_validate "https://www.arcgis.com/sharing/rest/content/items/${ITEM_ID}?f=json" "$TEMP_DESC" "$DESC_FILE"; then
  if [ ! -f "$DESC_FILE" ] || ! cmp -s "$DESC_FILE" "$TEMP_DESC"; then
    echo " - Change detected: Updating $DESC_FILE"
    cp "$TEMP_DESC" "$DESC_FILE"
    CHANGES_DETECTED=true
  fi
fi

echo "----------------------------------------"
if [ "$CHANGES_DETECTED" = true ]; then
  echo "Updates successfully downloaded. Ready to stage and commit."
else
  echo "No changes detected. Local files match the live web map."
fi
