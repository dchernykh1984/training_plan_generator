# Changelog

## [0.4.0](https://github.com/dchernykh1984/training_plan_generator/compare/v0.3.2...v0.4.0) (2026-12-22)


### Features

* **cli:** the cycling-site connector takes the site's address and a coach's member, and finds its account by the site's host ([7dba0e6](https://github.com/dchernykh1984/training_plan_generator/commit/7dba0e610040e7e7d98637f5e386eb9946750a72))
* **connectors:** put workouts into a member's Training on a cycling-site site with their personal token ([1ab7bcb](https://github.com/dchernykh1984/training_plan_generator/commit/1ab7bcbc011cde657acf8ed853ef2a5828a9a76d))
* **gui:** a cycling-site target sends to its credential's site and takes a coach's member id ([181c398](https://github.com/dchernykh1984/training_plan_generator/commit/181c39845239d43f3869e8350b5791775f1c5a2c))


### Bug Fixes

* **connectors:** a KeePass site entry with no password is refused as an empty token, not a crash ([20ece1f](https://github.com/dchernykh1984/training_plan_generator/commit/20ece1fb6ef8d0d5174cb468e5499b13c5812931))
* **connectors:** a local https site keeps the environment's CA bundle: only plain http is kept off proxies ([e458dfb](https://github.com/dchernykh1984/training_plan_generator/commit/e458dfb6aa3ace59dab57c026bacb8002b8bfc6d))
* **connectors:** a local site's token is never handed to a proxy the environment names ([68f5a0d](https://github.com/dchernykh1984/training_plan_generator/commit/68f5a0de5a6f6287effddfaa04231a27f208f795))
* **connectors:** a second workout of a name and day in one run is not sent, so the first stays on the site ([584e442](https://github.com/dchernykh1984/training_plan_generator/commit/584e442e5dcd8b7ae195fade54a1dcbd523ba51f))
* **connectors:** a second workout of a name and day in one run says it replaced the first on the site ([b283b5a](https://github.com/dchernykh1984/training_plan_generator/commit/b283b5ab78ef35fb313246ef3107780f6eb6b314))
* **connectors:** a site address with a user part or a backslash, or one urllib cannot read, is refused, its origin built from the host read ([df784ed](https://github.com/dchernykh1984/training_plan_generator/commit/df784edc42e3a4886133ffae67824ebdd02c5dee))
* **connectors:** a site host with an empty label or a space is refused, and a host urllib3 refuses says the site could not be reached ([0ce12e2](https://github.com/dchernykh1984/training_plan_generator/commit/0ce12e2d3ceabbca3dd6b83f120bee690ea396a5))
* **connectors:** a site token that is empty or not printable ASCII is refused with the right words, never crashing the run ([098a87b](https://github.com/dchernykh1984/training_plan_generator/commit/098a87bfaa936d686bdc27ebbeb21f20bb3a64e2))
* **connectors:** a site token with a space or a line break inside is refused without being shown ([c895c37](https://github.com/dchernykh1984/training_plan_generator/commit/c895c37fcaeee5cc2b8933cc591dab509fa5a824))
* **connectors:** a site's token goes only to the site its account was kept for, at its own address, over https and never after a redirect ([41944a4](https://github.com/dchernykh1984/training_plan_generator/commit/41944a4c8f67013bd65ac93a452176447817ad2e))
* **connectors:** the site's token is the requests' own auth, so no ~/.netrc entry takes its place ([cf7397f](https://github.com/dchernykh1984/training_plan_generator/commit/cf7397f866f77bf25d154292df3521a313f67ef2))
* **credentials:** a site's account is found by its own host in any case and written in any form, before a host that merely appears in another's address ([d154907](https://github.com/dchernykh1984/training_plan_generator/commit/d1549074314b18a32badb8add2d8c4552994f345))
* **gui:** a KeePass credential's URL says it is a cycling-site site's address ([0be8df2](https://github.com/dchernykh1984/training_plan_generator/commit/0be8df26221558002362c82d5306fcae74d5259d))
* **gui:** a member id pasted with spaces or a line break is kept, not dropped ([fefa5f6](https://github.com/dchernykh1984/training_plan_generator/commit/fefa5f6a896b9578e51fecf242395bd416cb3f60))
* **gui:** a member id takes digits alone, so a locale's group separator cannot drop a target silently ([70466ad](https://github.com/dchernykh1984/training_plan_generator/commit/70466ad04161cebb5560dbf3f5bdd08a6e804004))
* **gui:** a second account of one name and login is refused, since a target could not tell the two apart ([c947c54](https://github.com/dchernykh1984/training_plan_generator/commit/c947c54ff71fa160e0a2bc601e6e750165a425da))
* **gui:** a target whose name and login two accounts share is not sent, rather than to the first, perhaps another site ([28e52d2](https://github.com/dchernykh1984/training_plan_generator/commit/28e52d2b23bbd998f78aee0866ed50119d33c70c))
* **gui:** an account refused as a second alike is asked again with what was typed, with advice for a KeePass entry ([5df4823](https://github.com/dchernykh1984/training_plan_generator/commit/5df48238a9bb3323947fa3eb4234edbf943a01cb))
* **gui:** two accounts alike are told apart by the right advice, a KeePass entry's by its login ([43d292a](https://github.com/dchernykh1984/training_plan_generator/commit/43d292aaa6743894fd940ec1e190a99475439b92))


### Documentation

* the cycling-site connector, its token, its site address and a coach's member ([d2f0db8](https://github.com/dchernykh1984/training_plan_generator/commit/d2f0db8f9253d9d7e74bf70677780a49b62d56ac))
* the site's limits whole, and what a run does with two workouts of a name and day ([f9253f4](https://github.com/dchernykh1984/training_plan_generator/commit/f9253f41ec16f4109353fd04a5ba147a21f45e92))
* the site's limits, its address, a member's id and its KeePass entry ([948c39d](https://github.com/dchernykh1984/training_plan_generator/commit/948c39da84ebdacb66da4febe627e11f20a8cc68))

## [0.3.2](https://github.com/dchernykh1984/training_plan_generator/compare/v0.3.1...v0.3.2) (2026-11-15)


### Documentation

* say that docs commits cut a release too ([0d0ae60](https://github.com/dchernykh1984/training_plan_generator/commit/0d0ae605d82ab06b4acae372103e87f24aed72db))

## [0.3.1](https://github.com/dchernykh1984/training_plan_generator/compare/v0.3.0...v0.3.1) (2026-11-15)


### Documentation

* name the ARM64 file in the Linux run commands ([a09901c](https://github.com/dchernykh1984/training_plan_generator/commit/a09901c1075ce695e911f79efc39d5b85825aa84))
* use the real app name in the macOS quarantine command ([a23d615](https://github.com/dchernykh1984/training_plan_generator/commit/a23d61530f36fe122c5e5effb44ba7d105119f95))

## [0.3.0](https://github.com/dchernykh1984/training_plan_generator/compare/v0.2.1...v0.3.0) (2026-11-15)


### Features

* **adapters:** export rides as ERG files for TrainerRoad, ROUVY and Xert ([efa18e9](https://github.com/dchernykh1984/training_plan_generator/commit/efa18e918b327d02b29cb0b06c6c578ef269b1f8))
* **adapters:** export workouts as FIT files for watches and bike computers ([02e0e6b](https://github.com/dchernykh1984/training_plan_generator/commit/02e0e6bb41a984b2d678941197b8bcdf473a5239))
* **connectors:** put dated plans on the intervals.icu calendar ([8730cdd](https://github.com/dchernykh1984/training_plan_generator/commit/8730cdd87a3b27c6ecae9dbe12bbb70b2ccaac53))
* **connectors:** schedule dated plans in the Garmin Connect calendar ([c030789](https://github.com/dchernykh1984/training_plan_generator/commit/c030789d7f059759d3302aa96a35bca7015a21cf))
* **connectors:** write .zwo workouts into the Zwift custom workouts folder ([480917e](https://github.com/dchernykh1984/training_plan_generator/commit/480917e9afa232697d51e0456e776f5d9ff0400f))


### Bug Fixes

* **adapters:** refuse a repeat that would write out more than 1000 steps ([e54b8b4](https://github.com/dchernykh1984/training_plan_generator/commit/e54b8b4c39ea68702cc527d33f9074202ac15a9b))
* **cli:** say how to choose the folder when a file connector has none ([113f78b](https://github.com/dchernykh1984/training_plan_generator/commit/113f78b2721fce893b7ad3785fe2be4439d97ca2))
* **connectors:** find the Zwift folder when Windows keeps Documents in OneDrive ([f48c5be](https://github.com/dchernykh1984/training_plan_generator/commit/f48c5be616601c2538b02f094b6922413bd042fe))
* **connectors:** keep two same-name workouts on one day as two entries ([5853c9f](https://github.com/dchernykh1984/training_plan_generator/commit/5853c9f7839ed910ea42b95ad0e7cbbbe3d6f2fc))
* **connectors:** report a folder the system refuses as an error, not a crash ([a8f1852](https://github.com/dchernykh1984/training_plan_generator/commit/a8f1852c4b2fec98fed6acb6aef6d83e02ae2ea3))
* **connectors:** report an unexpected intervals.icu folders reply as a login error ([31f2b93](https://github.com/dchernykh1984/training_plan_generator/commit/31f2b93b53396941b51a725a14d5ad4a4afae9dc))
* **gui:** title the targets column for both credentials and folders ([8eb6691](https://github.com/dchernykh1984/training_plan_generator/commit/8eb66919c2535fc0ce2648e8c5a29f1e3c5dc522))


### Documentation

* note that Zwift's workout API is partner-only and rewrap the targets text ([ee69b50](https://github.com/dchernykh1984/training_plan_generator/commit/ee69b50677e677ca9f6b592ed84f4ec9a77d94ad))
* say when an adapter refuses a whole plan ([9b06826](https://github.com/dchernykh1984/training_plan_generator/commit/9b068265845ffb451bd9951a67683582f311404d))
* say which connector uses the indoor flag ([de58d2c](https://github.com/dchernykh1984/training_plan_generator/commit/de58d2ccb7e032dfdc6acef96efbf0c3be736659))

## [0.2.1](https://github.com/dchernykh1984/training_plan_generator/compare/v0.2.0...v0.2.1) (2026-11-15)


### Bug Fixes

* **adapters:** hide the escape in a numbered intervals.icu description ([5ef33a0](https://github.com/dchernykh1984/training_plan_generator/commit/5ef33a0f06874fb8ecac6441f0ee1cce5a2dfeff))
* **adapters:** keep intervals.icu steps whose name starts like a list ([5f88d3d](https://github.com/dchernykh1984/training_plan_generator/commit/5f88d3da94c54570ce6784de2bbd29d8b9ed581c))
* **adapters:** stop intervals.icu reading the description as an option ([622aabf](https://github.com/dchernykh1984/training_plan_generator/commit/622aabf10ea9b696cb83b73f7711dbdd3ad6a5da))

## [0.2.0](https://github.com/dchernykh1984/training_plan_generator/compare/v0.1.7...v0.2.0) (2026-11-15)


### Features

* **connectors:** upload workouts to intervals.icu ([#43](https://github.com/dchernykh1984/training_plan_generator/issues/43)) ([5bf41af](https://github.com/dchernykh1984/training_plan_generator/commit/5bf41aff1ff0b41b193137cb74b63a96c2a3be4d))

## [0.1.7](https://github.com/dchernykh1984/training_plan_generator/compare/v0.1.6...v0.1.7) (2026-11-07)


### Bug Fixes

* **ci:** restore the macos release asset, lost to a retired runner label ([46cfa69](https://github.com/dchernykh1984/training_plan_generator/commit/46cfa693781c24d4305cbfb3fe05666b6ce0cd6b))

## [0.1.6](https://github.com/dchernykh1984/training_plan_generator/compare/v0.1.5...v0.1.6) (2026-07-27)


### Bug Fixes

* keep the macos bundle file name free of spaces ([91660bd](https://github.com/dchernykh1984/training_plan_generator/commit/91660bdcf6fb72c536cb4f736141b14fda60c1d6))

## [0.1.5](https://github.com/dchernykh1984/training_plan_generator/compare/v0.1.4...v0.1.5) (2026-07-27)


### Bug Fixes

* give the macos bundle a proper identifier and version ([b5c80f4](https://github.com/dchernykh1984/training_plan_generator/commit/b5c80f45c0e38d9939b678265998ef205bea381d))
* show the full app name in the dock and task switcher ([b9621ed](https://github.com/dchernykh1984/training_plan_generator/commit/b9621ed11904283397b2232cfcf142fa78adcf70))

## [0.1.4](https://github.com/dchernykh1984/training_plan_generator/compare/v0.1.3...v0.1.4) (2026-07-25)


### Bug Fixes

* keep uv.lock in step with the released version ([4f3388e](https://github.com/dchernykh1984/training_plan_generator/commit/4f3388e3ccefbd94d1faa453cafc6f526c14015d))
* let credential and target dialog fields fill their rows too ([f8d7f38](https://github.com/dchernykh1984/training_plan_generator/commit/f8d7f38ebe52437ab9bc373bb937e0f772d64992))
* let the plan file path field fill the width of its row ([64f9ea5](https://github.com/dchernykh1984/training_plan_generator/commit/64f9ea58afc51362bf06aae1432f5efacdacd877))
* serialise release-please runs so the uv.lock push cannot race ([65a831c](https://github.com/dchernykh1984/training_plan_generator/commit/65a831cc0bd4b5701df8d03030d2ed161f29ca6a))
* stop the release lock step depending on skipped-step env evaluation ([d4f4b9f](https://github.com/dchernykh1984/training_plan_generator/commit/d4f4b9fc7e3093d762cfa6fb965d658a0920f8f9))

## [0.1.3](https://github.com/dchernykh1984/training_plan_generator/compare/v0.1.2...v0.1.3) (2026-07-25)


### Documentation

* explain how to run the app from a release ([fd6e908](https://github.com/dchernykh1984/training_plan_generator/commit/fd6e90882a7cb5bda6204c81930d1a3b66509afb))

## [0.1.2](https://github.com/dchernykh1984/training_plan_generator/compare/v0.1.1...v0.1.2) (2026-07-22)


### Bug Fixes

* draw the app icon instead of a blank placeholder ([a61c08d](https://github.com/dchernykh1984/training_plan_generator/commit/a61c08d3962ae2b5e67d99c04d6d61aaa870791b))
* embed the app icon in the macOS and Windows builds ([c875ee9](https://github.com/dchernykh1984/training_plan_generator/commit/c875ee926fa70bece18b1af703aafa4394719909))

## [0.1.1](https://github.com/dchernykh1984/training_plan_generator/compare/v0.1.0...v0.1.1) (2026-07-21)


### Bug Fixes

* reliable release builds (linux-aarch64 on ubuntu-24.04, drop Intel macOS) ([d65c369](https://github.com/dchernykh1984/training_plan_generator/commit/d65c36996d992d3d5ec6e94acafb8533e715ee0e))

## 0.1.0 (2026-07-21)


### Features

* add --login flag to filter credentials by account ([2f305fb](https://github.com/dchernykh1984/training_plan_generator/commit/2f305fbe98d2cba8f80a910b83cd0ae35fec8886))
* add CLI with upload subcommand ([ef0fab8](https://github.com/dchernykh1984/training_plan_generator/commit/ef0fab82cbf8b62126aa161efbecf29512922752))
* add credentials providers and registry ([09b8a5f](https://github.com/dchernykh1984/training_plan_generator/commit/09b8a5f2db7c28bbb27299b950ac5f7c3f68e12b))
* add duration_type to WorkoutStep ([f4d0789](https://github.com/dchernykh1984/training_plan_generator/commit/f4d0789e5a9e246433a43b033c8382e86c079239))
* add example workout JSON and README usage ([d1943d2](https://github.com/dchernykh1984/training_plan_generator/commit/d1943d26e3fc86bcc67002759d0d4dcb21d8ba99))
* add Garmin connector and connector registry ([e2ed040](https://github.com/dchernykh1984/training_plan_generator/commit/e2ed040d10c78caf41fb4ed702580cf115092576))
* add Garmin workout payload adapter ([c0aaaa6](https://github.com/dchernykh1984/training_plan_generator/commit/c0aaaa6cdb0d605db6a5d3dd52c80a8ac1339c88))
* add metadata fields to WorkoutPlan ([4471c6e](https://github.com/dchernykh1984/training_plan_generator/commit/4471c6ee1b479221e301f34066fcd2ee060876fe))
* add name field to WorkoutStep ([b610a65](https://github.com/dchernykh1984/training_plan_generator/commit/b610a659857b94bd8175ad3204c13c951a33ff7b))
* add PySide6 GUI with credentials management and plan upload ([8777258](https://github.com/dchernykh1984/training_plan_generator/commit/8777258013bb59a84a6ac99d4db891ad9a170502))
* add templates for workout, JSON credentials, and KeePass entry ([497e649](https://github.com/dchernykh1984/training_plan_generator/commit/497e6495a62e15df9a57221da82459a70faaf392))
* add Test button to check a credential without running an upload ([66e2628](https://github.com/dchernykh1984/training_plan_generator/commit/66e262879f09258c684fb4ca9a472a0c58325e99))
* add workout cache and run logger ([ed19ac5](https://github.com/dchernykh1984/training_plan_generator/commit/ed19ac599824626fc866631de63297604d8dba39))
* add workout data model and JSON parser ([5656133](https://github.com/dchernykh1984/training_plan_generator/commit/5656133480ce58a06d57c1a19e53522282e768bb))
* change default log dir to project-local logs/ and suppress Garmin login noise ([ccdb2e3](https://github.com/dchernykh1984/training_plan_generator/commit/ccdb2e38b8a9f38ac73584b2dbca808953da9550))
* enforce single-level repeat nesting ([14e0ddf](https://github.com/dchernykh1984/training_plan_generator/commit/14e0ddf65d1f1a1a617ed56b3ef2be1498b9fc9a))
* open the edit dialog on double-click in credentials and targets tables ([0f367c7](https://github.com/dchernykh1984/training_plan_generator/commit/0f367c7243cb5c7d40aaafc72758598de11d2239))
* support dict of workouts in plan file ([f981d39](https://github.com/dchernykh1984/training_plan_generator/commit/f981d394a9f26fbb62bc30953a64aedc256ad6c1))
* update example JSON and README with new input format fields ([beaec6e](https://github.com/dchernykh1984/training_plan_generator/commit/beaec6e07175e26fb8f2a8e3193d2c6fa218fe0d))
* upload every workout from a list-format plan file to a table of targets ([62cb415](https://github.com/dchernykh1984/training_plan_generator/commit/62cb415b1e02a1db221a4e270bb01cc0cc5a7dfc))
* validate target value ranges in parser ([5b380b3](https://github.com/dchernykh1984/training_plan_generator/commit/5b380b3a1673a210703b9341d1c0986fb4438298))
* warn when Garmin expanded step count exceeds limit ([3da2b78](https://github.com/dchernykh1984/training_plan_generator/commit/3da2b789b79b5aad686429afebf058c8dfaef4ad))


### Bug Fixes

* auto-scroll upload log to bottom when new lines arrive ([4e95fe3](https://github.com/dchernykh1984/training_plan_generator/commit/4e95fe383304d89cf69b8352536f7006da75bcb0))
* avoid re-reading plan file bytes for cache save in UploadWorker ([00283fd](https://github.com/dchernykh1984/training_plan_generator/commit/00283fd7d66ec8004723957de817e8e2c36f1929))
* cache the plan file once per run instead of duplicating it per workout ([74fd5af](https://github.com/dchernykh1984/training_plan_generator/commit/74fd5af2b68ac3d0ae537107c6bac497722029e5))
* call worker.wait() after waitSignal to prevent QThread use-after-free on Linux ([754eb3b](https://github.com/dchernykh1984/training_plan_generator/commit/754eb3b313eb79eab5726c052e1f814fe97124d5))
* clear UploadWorker reference after upload completes ([2615c46](https://github.com/dchernykh1984/training_plan_generator/commit/2615c465cd327fd35353b1eaf9794336ff9506dc))
* match KeePass entries by connector name in GUI to restore CLI parity ([e1c7a60](https://github.com/dchernykh1984/training_plan_generator/commit/e1c7a601ccb53fe488b2b5fdb706dbfe1d6c8b2b))
* relabel credential name field as KeePass title when KeePass source is selected ([20a44f3](https://github.com/dchernykh1984/training_plan_generator/commit/20a44f3842bafc6ccf09034098a07d6a149c427b))
* report the real problem when a plan file maps names to workouts ([4f880c8](https://github.com/dchernykh1984/training_plan_generator/commit/4f880c8920216d69fa0ee7c0cda71de18a70531b))
* scope KeePass provider cache to a single upload instead of a module global ([76232c6](https://github.com/dchernykh1984/training_plan_generator/commit/76232c6b16a2ac5bed1209d328ef53bd828741a5))
* upgrade garminconnect to 0.3.6 (CVE-2026-54447) and install Qt EGL libs in CI ([0d28e09](https://github.com/dchernykh1984/training_plan_generator/commit/0d28e0993fae65a51fcf86c2b7a6bf6a086f5eec))
* use stored credential URL for KeePass entry lookup in GUI upload ([dfa83a8](https://github.com/dchernykh1984/training_plan_generator/commit/dfa83a8479a2ee77d29259fc7748912f0b79f40f))
* validate KeePass path before prompting and stop overstating Test results ([58fb7c8](https://github.com/dchernykh1984/training_plan_generator/commit/58fb7c89590a42869826d6e779489332ea19aa74))


### Documentation

* add contributing guidelines to README ([a2018d9](https://github.com/dchernykh1984/training_plan_generator/commit/a2018d9dc3abc1ff9e9c5b614552351882f6a098))
* add setup instructions to README ([cd13e0c](https://github.com/dchernykh1984/training_plan_generator/commit/cd13e0c9337ff854f13a00e02b4bf4fb4eae8cbc))
* document dict-of-workouts plan file format in README ([1d3dc2c](https://github.com/dchernykh1984/training_plan_generator/commit/1d3dc2c60b2dab62c27e9ba966b59e91b4f28078))
* document how to launch the GUI and where its config is stored ([ef54878](https://github.com/dchernykh1984/training_plan_generator/commit/ef54878e442ecccbd69088937a63512e4482b7b2))
* document pre-commit setup and manual run command ([4ed7add](https://github.com/dchernykh1984/training_plan_generator/commit/4ed7add0cd26909356149c2a12aa80cafe6f6f3c))
* remove redundant credentials and workout inline example from README ([02b73b8](https://github.com/dchernykh1984/training_plan_generator/commit/02b73b89f9a0b2a6b403a3aafd2f6337793f2e6e))
