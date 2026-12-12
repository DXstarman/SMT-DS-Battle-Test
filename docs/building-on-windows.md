# Building the first 3DS test on Windows

This builds a small test program (`.3dsx`) that loads your own extracted game tables and lets
you browse the demon table with the D-pad. It is a toolchain test as much as anything: if it
runs, the whole path (code, build, console) works.

I could not compile this myself, so expect that a step may need a small fix. If anything fails,
copy the error text and send it to me.

## 1. Install devkitPro (one time)
1. Go to https://devkitpro.org/wiki/Getting_Started and download the Windows installer
   (`devkitProUpdater-....exe`).
2. Run it. When it asks which components to install, tick **3DS Development** (this brings the
   compiler and the 3DS libraries). Keep the default folder `C:\devkitPro`.
3. Let it finish. It can take a few minutes.

## 2. Make a project folder
1. Open File Explorer and go to `C:\devkitPro\examples\3ds\templates\hello-world`.
2. Copy that whole `hello-world` folder to `C:\ds3ds` (so you have `C:\ds3ds\Makefile`,
   `C:\ds3ds\source`, and so on).
3. Open `C:\ds3ds\source` and **delete everything inside it**.
4. Copy the three files from this repository's `3ds\source` folder (`main.c`, `ds_core.c`,
   `ds_core.h`) into `C:\ds3ds\source`.

## 3. Build
1. Open `C:\devkitPro\msys2\msys2.exe` (a black terminal window opens).
2. Type these two lines, pressing Enter after each:

       cd /c/ds3ds
       make

3. If it works you get a file called `ds3ds.3dsx` in `C:\ds3ds`.

## 4. Put your game tables where the program looks
Copy these five files from your own extracted game folder into a folder named `ds` at the root
of the 3DS SD card (or the emulator's virtual SD card):

    COMBAT.BIN  DEVILS.BIN  DVLMAP.BIN  MAGTBL.BIN  ITEMTBL.BIN

Use the **original (unpatched)** `COMBAT.BIN` if you have it; the program only reads small
tables from it. These are your own files; do not share them.

## 5. Run it
- **Emulator (easiest to try first):** Azahar (successor of Citra). Use File > Load File and pick
  `ds3ds.3dsx`. Its virtual SD card folder can be opened from the File menu (look for the option
  that opens the emulator's data folder, then the `sdmc` folder inside it). Put the `ds` folder there.
- **Real 3DS with homebrew:** copy `ds3ds.3dsx` into the `3ds` folder on the SD card, put the `ds`
  folder at the SD card root, and launch it from the Homebrew Launcher.

You should see "Demon record 1 of 255" with level, HP, MP, stats and the derived numbers.
Up/Down changes the record by 1, Left/Right by 10, START exits. Record 1 should show level 82,
HP 1099, MP 490.

If it says "Could not load the game tables", the files are not in the `ds` folder on the (virtual) SD card.
