# Transfer Local LAN v3 (Nativ, fara HTML)

Aplicatie nativa de transfer si rulare fisiere in reteaua locala (PC & Android), cu interfata curata, aerisita si permisiuni granulare.

## Noutati in v3
- **Toate dispozitivele vizibile in fereastra**: panoul din stanga afiseaza permanent toate dispozitivele (Online cu punct verde, Offline cu punct gri).
- **Dosare + indicator de acces**: cand apesi pe un dispozitiv, vezi toate dosarele lui partajate, impreuna cu etichete clare (`Citire`, `Transfer`, `Scriere`) sau `Fara acces (Blocat)`.
- **Permisiuni pe dispozitiv SI pe dosar**: in sectiunea **Permisiuni**, alegi dispozitivul si bifezi exact pe fiecare dosar in parte ce drepturi ii oferi (plus buton rapid `Tot` / `Nimic`).
- **Bara de transfer detaliata**: in partea de jos apare grafic bara de progres, procentul exact (`%`), cat s-a transferat (`MB`/`GB`), cat a ramas, totalul, viteza (`MB/s`) si timpul estimat.
- **Rulare directa**: apesi `Ruleaza` pentru streaming direct (VLC/mpv pe PC, player nativ pe Android) sau deschidere nativa.

## Rulare si compilare
1. **Rulare rapida (Windows)**: dublu-click pe `run_pc.bat`.
2. **Creare `.exe` (Windows)**: dublu-click pe `build_windows.bat` -> `dist/TransferLocalLAN.exe`.
3. **Creare `.apk` (Android)**: incarca pe GitHub -> **Actions** -> **Build APK and EXE** -> **Run workflow** -> descarca `TransferLocalLAN-Android-APK`.
