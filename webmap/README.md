# Ako'ako'a Web Map Backup

This repository contains a simple bash script (`backup_map.sh`) to version control a public ArcGIS Online Web Map.

## What the Code Does

The script safely fetches the underlying JSON definitions for the web map using the ArcGIS REST API. It downloads two specific components:

- **Web Map Data** (`akoakoa_webmap_data.json`): The core configuration containing the operational layers, basemap, and renderer properties.
- **Web Map Description** (`akoakoa_webmap_description.json`): The item metadata containing the title, snippet, summary, and tags.

When executed, the script downloads these into temporary files, checks for HTTP failures or hidden API errors, and normalizes the output using `jq`. It then performs a byte-by-byte comparison against your existing local files. If a change is detected on ArcGIS Online, it updates your local files so they can be staged and committed to version control.

## Prerequisites

- `curl`
- `jq`
- `git`

## How to Use It

1. **Make the script executable** (you only need to do this once):

   ```bash
   chmod +x backup_map.sh
   ```

2. **Run the utility** from your terminal:

   ```bash
   ./backup_map.sh
   ```

3. **Review and commit changes**:
   If the script reports that changes were detected, use Git to commit the new JSON state:

   ```bash
   git diff
   git add .
   git commit -m "Update web map configuration"
   ```

## How to Recover the Web Map

If a mistake is made and the live web map breaks, you can use this repository to restore it to a previous working state.

1. **Find the Last Working Version:**
   Check your Git history to find the last stable commit, then check out that version of the file:

   ```bash
   git log --oneline
   git checkout <commit-hash> akoakoa_webmap_data.json
   ```

2. **Restore via ArcGIS Assistant:**
   - Open your web browser to the web map (item 4c4ad2303aef4014b3ce6da2e70c0ef8) in ArgGIS Assistant, [here](https://assistant.esri-ps.com/item/4c4ad2303aef4014b3ce6da2e70c0ef8/json/data?queryScope=USER).
   - Log in, if needed.
   - Click the **Data** tab.
   - Click the **Edit** (pencil) icon.
   - Open your local `akoakoa_webmap_data.json` file in a text editor (like vim or Joplin), copy its entire contents, and paste it over the broken JSON in ArcGIS Assistant.
   - Click **Save**.

3. **Restore Metadata (If Necessary):**
   If the tags or item description were also lost, follow the exact same process for the **Description** section using the `akoakoa_webmap_description.json` file. [Direct link](https://assistant.esri-ps.com/item/4c4ad2303aef4014b3ce6da2e70c0ef8/json/description?queryScope=USER).
