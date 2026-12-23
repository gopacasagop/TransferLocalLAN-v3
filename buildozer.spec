[app]
title = Transfer Local LAN
package.name = transferlocallan
package.domain = org.localnet
source.dir = .
source.include_exts = py,png,jpg,ico,kv,atlas,json
version = 3.4
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/icon.png
presplash.color = #1E293B
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,flask==3.0.3,werkzeug==3.0.4,jinja2,markupsafe,itsdangerous,click,blinker
orientation = all
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,CHANGE_WIFI_MULTICAST_STATE,WAKE_LOCK,MANAGE_EXTERNAL_STORAGE,REQUEST_INSTALL_PACKAGES,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES,READ_MEDIA_VIDEO,READ_MEDIA_AUDIO
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.allow_backup = True
android.uses_cleartext_traffic = True

[buildozer]
log_level = 2
warn_on_root = 1
