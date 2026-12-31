# ʻĀkoʻakoʻa Geoportal

The code for the geoportal at [maps.akoakoa.org](https://maps.akoakoa.org), an ArcGIS Experience Builder
(Developer Edition 1.16) app. The site and its web map are released together from this repository.

| Folder | What it holds |
|---|---|
| `website/` | The built site. Cloudflare publishes this folder: `main` is live, and other branches get a preview address. |
| `webmap/` | A copy of the web map the site uses |
| `app/` | A copy of the editable app from Experience Builder |
| `scripts/portal.py` | Keeps the three in step |

## The one rule

**Never edit a released web map in AGOL.** Edits there go live at once and can't be undone from here.
Make a copy for each release instead.

## Making a release

1. Start a branch: `git switch -c v3.3`
2. **To change the map:** open the current map in Map Viewer, choose **Save as** and give it the new version
   number. Edit the copy and share it with Everyone. Close Experience Builder, then run this with the ID from
   the end of the copy's address:

   ```bash
   scripts/portal.py map <new web map ID>
   ```

3. **To change the app:** edit, publish and download it in Experience Builder. Don't unzip the download:

   ```bash
   scripts/portal.py build ~/Downloads/<name>.zip
   ```

   If you are changing both, do the map first.
4. If you edit the new map again before releasing it, run `scripts/portal.py save-map`.
5. Run `scripts/portal.py check`, look at `git diff`, then commit and push the branch.
6. Test the branch's Cloudflare preview. If it is good, merge it into `main` and tag it: `git tag v3.3`

## Going back

Revert the release's commit (`git revert`, with `-m 1` for a merge commit), run `scripts/portal.py bump`,
commit and push. The site returns to its earlier web map as well, so keep old maps in AGOL. To carry on
editing from there, close Experience Builder and copy `app/` over its `server/public/apps/0/`.

If a web map itself was damaged, paste `webmap/akoakoa_webmap_data.json` into its **Data** tab in
[ArcGIS Assistant](https://assistant.esri-ps.com/).

This covers the map's layer list, styles and pop-ups, but not the data in its layers. Versions share those.

## Build numbers

Experience Builder names its output folder `cdn/<number>/`, which made every file look changed in git. The
files now stay in `website/build/`. `index.html` still uses `cdn/<number>/`, and `website/_redirects` points
that address to the folder. The number has to rise with every release so that browsers drop their saved copies;
the script does this.

Experience Builder itself and the source of the custom layer list (`akoakoa-list`) are not in this repository.
