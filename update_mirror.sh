#!/usr/bin/env bash
# 创游世界镜像 · 每日一键更新
# 1) 增量抓目录与构建清单  2) 生成 M3 网页与手机端页面  3) 重打 APK
set -uo pipefail

ROOT=/home/user/builda-mirror
SDK=$HOME/android-sdk
JDK=$HOME/jdk17
BT=$SDK/build-tools/34.0.0
AJ=$SDK/platforms/android-34/android.jar
APKSRC=$HOME/apk

export ANDROID_HOME=$SDK
export JAVA_HOME=$JDK
export PATH=$JDK/bin:$BT:$PATH

cd "$ROOT" || exit 1
STAMP=$(date '+%Y-%m-%d %H:%M')
echo "[$STAMP] 开始更新"

# 1. 数据
python3 update_data.py || { echo "数据更新失败"; exit 1; }

# 2. 页面
python3 gen_html.py || { echo "M3 页面生成失败"; exit 1; }
python3 gen_app.py  || { echo "App 页面生成失败"; exit 1; }

# 3. APK（默认关闭：2026-12-10 起不再维护 APK，只出网页）
ENABLE_APK="${ENABLE_APK:-0}"
if [ "$ENABLE_APK" = "0" ]; then
  echo "跳过 APK：已停维护（需要时 ENABLE_APK=1 再跑）"
else
if [ -x "$BT/aapt2" ] && [ -f "$APKSRC/AndroidManifest.xml" ]; then
  cp out/创游世界-APP.html "$APKSRC/assets/www/index.html"
  cd "$APKSRC" || exit 1
  # 版本号自增（清单为准，aapt2 的 --version-code 会被清单覆盖）
  OLDVC=$(grep -o 'android:versionCode="[0-9]*"' AndroidManifest.xml | grep -o '[0-9]*')
  OLDVN=$(grep -o 'android:versionName="[0-9.]*"' AndroidManifest.xml | head -1 | grep -o '[0-9.]*')
  NEWVC=$((OLDVC+1)); NEWVN=$(python3 -c "print('$OLDVN'.rsplit('.',1)[0]+'.'+str(int('$OLDVN'.rsplit('.',1)[1])+1))")
  sed -i "s/android:versionCode=\"$OLDVC\"/android:versionCode=\"$NEWVC\"/; s/android:versionName=\"$OLDVN\"/android:versionName=\"$NEWVN\"/" AndroidManifest.xml
  rm -f out/base.apk out/unsigned.apk out/aligned.apk out/创游游戏库.apk
  "$BT/aapt2" link -o out/base.apk -I "$AJ" --manifest AndroidManifest.xml \
      -A assets --java out/gen out/res.zip --min-sdk-version 21 \
      --target-sdk-version 34 >/dev/null
  cp out/base.apk out/unsigned.apk
  (cd out && zip -q -j unsigned.apk classes.dex)
  "$BT/zipalign" -f -p 4 out/unsigned.apk out/aligned.apk
  "$BT/apksigner" sign --ks debug.keystore --ks-pass pass:android --key-pass pass:android \
      --ks-key-alias androiddebugkey --out out/创游游戏库.apk out/aligned.apk
  cp out/创游游戏库.apk "$ROOT/out/创游游戏库.apk"
  echo "APK ok $(du -h "$ROOT/out/创游游戏库.apk" | cut -f1)"
else
  echo "跳过 APK：构建链不完整"
fi
fi

cd "$ROOT" || exit 1
echo "HTML $(du -h out/全部游戏-M3.html | cut -f1) / APP $(du -h out/创游世界-APP.html | cut -f1)"
echo "DONE $(date '+%Y-%m-%d %H:%M')"
