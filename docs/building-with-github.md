# Building with GitHub (no tools on your PC)

1. Make a free account at github.com and create a new **private** repository.
2. Click "uploading an existing file" and drag in everything from this folder
   (including the hidden `.github` folder; if your file explorer hides it,
   turn on "Hidden items" in Windows Explorer's View menu).
3. Open the **Actions** tab, choose "Build 3DS test program", press **Run workflow**.
4. When it shows a green tick (about 2-3 minutes), open it and download
   `ds3ds-test-3dsx` at the bottom. Unzip it to get `ds3ds.3dsx`.
5. Put `ds3ds.3dsx` in the `3ds` folder of your 3DS SD card (or Azahar's virtual SD),
   and the five table files in an `ds` folder at the SD card root.

The repository contains no game data, so keeping it private is just a precaution.

## Using the test program
Up/Down and Left/Right browse demons. Press **A** to start a demo fight between the shown demon and the next
record; **A** again plays a round, **B** goes back. START exits.
