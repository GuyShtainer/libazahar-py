# p16 nfc report (read-only; nothing measured, nothing run, no repo file changed, no key/tag file touched)
AZ = dl/azahar-src/build-src/azahar-unified-source-2126.2/src. Patches checked: 0007 (HTTP cert only), 0008 (key.cpp GetKeysStream returns empty). None touch NFC.

## Service calls (read) core/hle/service/nfc/nfc_u.cpp:16-47, nfc_m.cpp:16-50
- nfc:u and nfc:m share one Module/NfcDevice (nfc.cpp:707-717). nfc:u = 0x01-0x1B real handlers; nullptr (unimplemented): 0x0A Restore, 0x0E, 0x1C-0x22. nfc:m adds 0x401-0x407 (Format, GetAdminInfo, GetEmptyRegisterInfo, SetRegisterInfo, DeleteRegisterInfo, DeleteApplicationArea, ExistsApplicationArea).
- Marked "(STUBBED)" in log but still return success: Connect (nfc.cpp:96, calls StartCommunication, hack at nfc_device.cpp:180), Disconnect (:113), GetConnectResult (:359, always Success, 0), Format (:567).
- TrainTag mode (3): Initialize returns success without work (nfc.cpp:44-46). Ntag(1) and Amiibo(2) both call device->Initialize (:40-42). libctru NFC_OpType_NFCTag=2 -> Amiibo (nfc.h:23-28; libctru nfc.h:31).
- Real: Initialize/Finalize, StartDetection (arg ignored, TagProtocol::All, :135), StopDetection, Mount (Amiibo mode -> MountAmiibo, :180-183), Unmount (ResetTagScanState), Flush, Get/Activate/Deactivate events, GetStatus, GetTargetConnectionStatus, GetTagInfo/GetTagInfo2, OpenApplicationArea, Create/Read/WriteApplicationArea, GetNfpRegisterInfo/CommonInfo, InitializeCreateInfo, MountRom, GetIdentificationBlock.
- RestoreAmiibo device fn is a no-op success ("Not Implemented", nfc_device.cpp:692).

## File formats and keys (read)
- Front end loads ONE format: raw file read into a 0x21C = 540-byte block (nfc_device.cpp:55-72; size nfc_types.h:322,336). A 572-byte dump (with signature) is read as its first 540 bytes. A SHORT file is accepted: ReadBytes returns bytes read, only 0 fails (file_util.h:454, nfc_device.cpp:67); rest of the buffer stays as it was (inference: zeros after Initialize).
- Validity check IsAmiiboValid (amiibo_crypto.cpp:21-70): uid check byte (0x88 ^ uid0..2 == uid3), uid4^5^6^nintendo_id == lock_bytes[0], static_lock 0xE00F, compat container 0xEEFF10F1, tag_type Type2, (dynamic_lock&0xFFFFFF)==0x0F0001, CFG0 0x04000000, CFG1 0x5F.
- Path A "plain" (decrypted NTAG215File layout, nfc_types.h:293-322): file passes IsAmiiboValid as-is (nfc_device.cpp:73,94-99). No key needed. NOT write-protected (:74) -> Flush writes tag.file back to the same path (:300-309).
- Path B, encrypted or bare layout: decoding it needs keys that only a user could supply. Our core loads none (patch 0008) and will not (legal consult 2026-12-22). Without them AZ takes the keyless fallback described in this report (invented data, write-protected). [Shortened by the main loop: key entry names removed.]
- NO key file (our case, patch 0008): path B file loads via the fallback "Loading amiibo without keys" (nfc_device.cpp:99-107): BuildAmiiboWithoutKeys (:1082-1102) makes a fake decoded tag (name "citrAmiibo", default Mii, appdata not initialised), sets is_plain_amiibo=true and is_write_protected=true. So a real encrypted dump mounts keyless but with invented register data, and Flush skips the write (:285-288, returns Success).
- Bare NTAG215 with the right constants but invalid uid/lock = IsAmiiboValid false -> Mount returns ResultNotSupported (:344). The keyless fallback does not check validity before building, so Mount is the gate.
- Keys: with 0008 nothing is ever loaded, so path B decode is impossible and path A + keyless fallback are the only routes. Never loaded any key; names above are from source only.

## Front end (read)
- Core API: Service::NFC::Module::Interface via sm.GetService<...>("nfc:u"): LoadAmiibo(path) (nfc.cpp:700), RemoveAmiibo() (:704), IsSearchingForAmiibos(), IsTagActive() (:690-698). Qt: citra_qt/citra_qt.cpp:3037-3100, takes system.Kernel().GetHLELock(); Android native.cpp:1070-1096 (no lock).
- LoadAmiibo succeeds only if device is_initalized and device_state==SearchingForTag (nfc_device.cpp:57-66), i.e. the guest has already called Initialize + StartDetection. Otherwise returns false; the tag is not queued.
- citra_libretro has NO nfc reference (grep of citra_libretro and citra_meta: none). Our repo: no nfc/amiibo code in core/ host/ python/ tests/ (only docs). So no libretro path today; no exported function.
- Thread: libretro runs retro_run/serialize sequentially on the host's calling thread (citra_libretro.cpp:720-735 comment), so a new export called between retro_run calls is race-free; the lock is still wise (recursive mutex, kernel.h:381).

## Timing (read)
- LoadAmiibo sets state TagFound, signals tag_in_range_event immediately (:80-84) and schedules a CoreTiming removal 3000 ms of guest time later (:1104-1115; msToCycles). Every Mount/GetTagInfo/OpenAppArea/Read/GetRegister/Flush etc. calls RescheduleTagRemoveEvent and restarts the 3 s (nfc.cpp:177,314,336,368,...). So a guest that stops polling loses the tag after 3 s guest time (~180 frames at 59.83), then the deactivate event fires and file path is cleared (:116-120). Repeatability: the timer is in guest cycles, the event signal is applied at the host call point, so the same host frame -> same result (inference; not run).
- Where the call lands: between retro_run calls = at a frame boundary; guest sees the event at its next wait/poll (inference).

## State save (read)
- NfcDevice serialize (nfc_device.cpp:18-35): both events, all flags, device/connection/communication state, amiibo_filename, tag, encrypted_tag (raw 0x21C each), is_tag_in_range, is_write_protected; Module keeps nfc_mode (nfc.cpp:18-22). CoreTiming event_queue serialized (core_timing.h:241-243) so the pending 3 s removal survives (inference that registered-by-name events restore; not run).
- Caveat: amiibo_filename is a host path baked into the state; write-back after restore goes to that path (Flush :299). If the file moved, Flush returns OperationFailed (:310-312).

## Write-back (read)
- Path A: Flush (guest call 0x09, after nfcUpdateStoredAmiiboData in libctru) writes 540 bytes of tag.file with "wb" truncating the file (nfc_device.cpp:299-309). Also bumps write_counter and write_date (:276-283). Mount-less changes in RAM only until Flush.
- Path B keyless: write skipped, return Success (:285-288). No write-back ever.
- Path B with keys: re-encrypts and writes (not reachable for us).

## libctru app view (read /opt/devkitpro/libctru/include/3ds/services/nfc.h, examples/3ds/nfc/source/main.c)
Sequence: nfcInit(NFC_OpType_NFCTag) -> nfcStartScanning(0) -> poll nfcGetTagState (InRange=3 after host load; DataReady=5 after nfcLoadAmiiboData) -> nfcGetTagInfo -> nfcLoadAmiiboData (Mount) -> nfcGetAmiiboSettings / nfcGetAmiiboConfig -> nfcOpenAppData / nfcReadAppData / nfcInitializeWriteAppData / nfcWriteAppData / nfcUpdateStoredAmiiboData -> nfcResetTagScanState -> nfcStopScanning -> nfcExit.
With a synthetic tag (inference from the handlers above; none run):
- Path A plain tag (valid constants, appdata_initialized=0): Init, StartScanning, GetTagState(InRange), GetTagInfo (uuid + Type2, nfc.cpp:331-350), LoadAmiiboData(Mount) succeed. GetNfpCommonInfo/RegisterInfo succeed if amiibo_initialized=1 else NeedRegister (nfc_device.cpp:530-533). OpenAppData returns NeedCreate when appdata_initialized=0 (:721-724), then InitializeWriteAppData (CreateApplicationArea) writes; UpdateStored (Flush) writes the file. App data id must match for open (:726-729).
- Path B keyless: the same calls succeed against invented data (name citrAmiibo, appdata not initialised); app data lives in RAM only, Flush "succeeds" without writing.
- Needs a guest that can reach nfc:u: example README says New3DS \*hax payload gives access; under Azahar nfc:u is registered as HLE (service.cpp:91 {"NFC", 0x00040130'00004002 ... false}); whether a homebrew .3dsx under the libretro core may open nfc:u is NOT checked (no exheader/access list test).
- Not checked: GetStatus/GetTargetConnectionStatus values libctru derives tag state from; TagInfo2 layout; MountRom; running anything.

## Smallest core patch (design options, no plan)
- Option 1 (core patch, ~20-40 lines): add exports in citra_libretro.cpp, e.g. lazpy_nfc_load(path) and lazpy_nfc_remove(), each: take System::GetInstance(), sm.GetService<Service::NFC::Module::Interface>("nfc:u"), lock Kernel().GetHLELock(), call LoadAmiibo/RemoveAmiibo (nfc.cpp:700,704), return bool. Needs include of core/hle/service/nfc/nfc.h and the sm lookup, same as citra_qt.cpp:3037-3081. Pattern for exports: existing lazpy_* in citra_libretro.cpp (header line 4). Plus host/ binding and a Python method; the Python side must write the tag file (host disk) and pass its path. Optional second export for IsSearchingForAmiibos (:690) so Python can wait for the guest to be searching instead of a blind retry.
- Option 2 (host-only): none found. The libretro core has no NFC entry; a state-edit route (patching tag/encrypted_tag/device_state in a saved state) would need the Boost archive layout and be fragile (inference, not tried).
- Python must generate a synthetic tag: path A needs a 540-byte NTAG215File with valid uid check bytes and constants listed above; it contains no key or dump, so it is fine for the repo (legal: owner decision; no real amiibo data is needed).

## Not checked
No build, no run, no guest app test; DLPNFCDataKey slot setup details; whether state restore re-creates the registered event type safely; GetHLELock needed in libretro; HLE-vs-LLE meaning of the false flag at service.cpp:91; exact guest wake timing.
