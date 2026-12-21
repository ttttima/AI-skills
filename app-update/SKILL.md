---
name: app-update
description: Adds in-app updates to an Android app that is distributed as an APK through GitHub releases - a once-a-day check, an "Update now" card in the app's own theme and languages, download with progress, install over the old version - and keeps every update small by moving big, rarely changing files (models, databases, media) out of the APK into a one-time download. Also sets up signing and a one-command release script. Use when the user wants an app to update itself, "auto update", "check for updates", in-app updates from GitHub, smaller or partial updates, or to publish a new version of an app that already uses this. Not for apps updated through Google Play or the App Store.
---

# App update

Gives an Android app this behaviour:

- When the app starts, at most once a day, it asks GitHub for the latest release. If there is a
  newer version, a card appears on the first screen: version, download size, what is new, and
  **Update now**. Otherwise nothing is shown.
- One tap downloads the APK with a progress bar and opens Android's own confirmation. The new
  version replaces the old one and keeps the user's data.
- Settings has a "Check automatically" switch and a "Check for updates" row.
- Updates contain only what changes. Android always installs a complete APK, so a big file that
  stays the same is taken out of the APK and downloaded once; later updates never fetch it again.
- Publishing is one command on the developer's own computer: `bash scripts/release.sh v1.2.3 notes.md`.

The templates are working code. Change their look to fit the app, not how they work.

## 1. Look at the app first

- It is an Android app in Kotlin, and its repository on GitHub is **public**: the app downloads
  releases without a login, so a private repository cannot work. If it is private, say so and
  stop; never put a token in the app.
- Compose with Material 3 is used for the screens. With XML views, keep `Updater.kt` and
  `Releases.kt` and build the same card from `Updater.state` in the app's own way. For Flutter
  or React Native, use the same two files behind a platform channel.
- Note the app's theme, its card, button and list styles, the languages it has, its first
  screen, its settings screen, and how it is signed and released today.
- `minSdk` 26 or higher is what this was tested on.

## 2. Copy the templates

```bash
python <this skill's folder>/scripts/install.py <project folder>
```

It reads the package, the GitHub repository and the app name from the project and prints them:
check them. It adds the texts only for languages the app has, and names those you must translate.
It overwrites nothing. Add `--no-assets` if the app has no big files (step 5).

## 3. Connect it

**Build file** (`app/build.gradle.kts`; write the same in Groovy if the project uses it):

```kotlin
import java.util.Properties

// The release key, from the git-ignored keystore.properties. Every release needs the same key.
val keystoreProps = Properties().apply {
    val f = rootProject.file("keystore.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    defaultConfig {
        // scripts/release.sh passes these from the tag (v1.2.3 -> 10203).
        versionCode = providers.environmentVariable("VERSION_CODE").orNull?.toInt() ?: 1
        versionName = providers.environmentVariable("VERSION_NAME").orNull ?: "1.0.0-dev"
        buildConfigField("String", "UPDATE_REPO", "\"OWNER/NAME\"")
    }
    signingConfigs {
        if (keystoreProps.isNotEmpty()) create("release") {
            storeFile = file(keystoreProps.getProperty("storeFile"))
            storePassword = keystoreProps.getProperty("storePassword")
            keyAlias = keystoreProps.getProperty("keyAlias")
            keyPassword = keystoreProps.getProperty("keyPassword")
        }
    }
    buildTypes {
        release { signingConfig = signingConfigs.getByName(if (keystoreProps.isNotEmpty()) "release" else "debug") }
    }
    buildFeatures { buildConfig = true }
}

dependencies {
    // Needed if the app does not have them yet, in the versions it already uses:
    // androidx.lifecycle:lifecycle-runtime-compose, org.jetbrains.kotlinx:kotlinx-coroutines-android
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303") // org.json is only a stub in local unit tests
}
```

If the app was already released with a `versionCode` above what its next tag gives, pick a
higher version number: Android refuses to go down.

**Manifest**:

```xml
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />
<!-- inside <application> -->
<receiver android:name=".update.InstallResultReceiver" android:exported="false" />
```

**Screens**:

```kotlin
UpdateBanner(Modifier.padding(top = 24.dp))  // first screen: checks once a day, usually invisible
UpdateSettings()                             // settings screen, under the app's own "Updates" heading
```

## 4. Make it look like the app

The composables take every colour, shape and text style from `MaterialTheme`, so the app's theme,
light and dark, applies by itself. Then make them feel native to this app:

- Must be inside the app's theme. If the app has its own `AppCard`, `PrimaryButton`, list row or
  spacing values, use those in `UpdateUi.kt` instead of the Material ones.
- Match its settings rows (icons, dividers, headings) and its animations and tone of voice.
- Translate `strings_update.xml` into every language the app has. If the app resolves texts its
  own way, or already has a settings store or dependency container, follow that.
- Look at it in light and dark, and in the longest language.

## 5. Keep updates small

Build a release APK and list its biggest files:

```bash
python -c "import sys,zipfile; [print(i.compress_size//1000,'kB',i.filename) for i in sorted(zipfile.ZipFile(sys.argv[1]).infolist(), key=lambda i:-i.compress_size)[:10]]" app/build/outputs/apk/release/app-release.apk
```

- Turn on `isMinifyEnabled` and `isShrinkResources` for release builds if they are off, and test
  that build: it can break reflection.
- A file of several MB that rarely changes (a model, a database, media) goes out of the APK:
  1. `bash scripts/host-asset.sh path/to/file` uploads it to its own GitHub pre-release and prints
     a line. This publishes the file, so get the user's yes first.
  2. Put that line in `RemoteAssets.ALL` and delete the file from `assets/` or `res/raw/`.
  3. Show `RemoteAssetCard(asset)` on the first screen and keep what needs the file disabled until
     `AssetStore.get(context, asset).state` is `Ready`. Background work calls `awaitReady()` first.
     Read it from `AssetStore.get(context, asset).file`.
  4. If the old version copied the bundled file into its own storage, pass that place as
     `legacyPath` (relative to `filesDir`), so existing users download nothing.
  5. Exclude `<exclude domain="file" path="remote-assets" />` in the app's backup rules.
- Code, texts and small images stay in the APK. Native libraries must too: Android only runs
  code that was installed. Ship only the ABIs that are needed.
- Tell the user the trade-off: a new install needs internet once, on first launch.

## 6. Signing

Android accepts an update only if it is signed with the same key as the installed app.

- Look for an existing release key first and keep using it. Only if there is none, ask the user,
  then run `bash scripts/make-signing-key.sh`. It stores the key outside the repository.
- Never print, commit or upload the key or its passwords. Tell the user where the key is and that
  losing it means no installed copy can ever be updated again.
- If people have the app from a build signed with another key (often the debug key), they must
  uninstall once. Say so, and offer an export of their data first if the app has any.

## 7. Release

Publishing is public: do it only when the user asks for it, and only that version.

1. Commit and push. Write short notes, in the words of the app's users: the card shows the first
   lines. `bash scripts/release.sh v1.2.3 notes.md` then runs the tests, builds, checks the
   version, the key and the hosted files, and publishes when the APK is uploaded.
2. After the first release, commit the `scripts/release-cert.sha256` it creates. Later releases
   are refused if they are signed with another key.
3. Confirm that `https://api.github.com/repos/OWNER/NAME/releases/latest` names the new tag and
   has the APK, and give the user the link and the size.

Copies installed before the updater was added do not have it, so that version must be installed
by hand once. Every version after it arrives in the app.

## Check your work

- `./gradlew testDebugUnitTest assembleRelease` passes.
- On a device or emulator: "Check for updates" answers, and with a lower version installed the
  card appears, downloads and reaches Android's confirmation. A debug build cannot finish the
  update (different key), so finish it once with a release build of a lower version.
- With no internet: the first screen stays quiet and Settings says it could not check.
- Tell the user what you did not test.

## When something goes wrong

| What happens | Why |
|---|---|
| "No published version found yet" | The latest release has no `.apk`, is a draft or pre-release, or its tag is not `v1.2.3` |
| The same update is offered again and again | The APK was built without `VERSION_CODE` |
| "Signed differently" | Another key: a debug build, or a new keystore |
| Could not check, but the internet works | GitHub allows 60 checks an hour per IP address without a login |
| A one-time download fails its check | The file changed: run `host-asset.sh` again and use the new line |
