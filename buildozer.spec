[app]
title = Mutant Hunter
package.name = mutanthunter
package.domain = org.mutanthunter
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,wav,json
version = 0.1
requirements = python3,kivy
orientation = landscape
fullscreen = 1
android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.archs = arm64-v8a
android.api = 33
android.sdk_path = /usr/local/lib/android/sdk
android.skip_update = True
android.build_tools_version = 33.0.2
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 0
