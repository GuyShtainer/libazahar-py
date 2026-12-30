libazahar-py sdopen test app (laz-530): opens a NEW SD file on a button press (A read, B write, X both through a fresh SDMC archive; fopen and FSUSER_OpenFile; L writes a file in an SD extra-data archive, R one in the NAND archive) and records the result codes in the global g_sd530 and sdmc:/sd530/log.txt. Driver: runs/p16/sd/drive.py in the main checkout. Build like testapp-probe. Licence GPLv3 or later. At start it also creates extra data (id 0x4C5A0530) and opens it and the NAND archive (records kinds 16-18, press 0).

Y: reads the next 16 bytes of `/sd530/held.bin`, which it opens at the first press and keeps open (record kind 19).

SELECT, the d-pad and START are the presses of the card failure tests (`source/card.h`): every call's answer and `errno`, and free space in all three calls, in the global `g_sd60`. They write nothing to a log on the card.
