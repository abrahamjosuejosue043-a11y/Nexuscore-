pluginManagement {
    repositories {
        // Mirror Maven Central to avoid transient HTTP 429 responses from repo.maven.apache.org.
        maven {
            name = "GoogleMavenCentralMirror"
            url = uri("https://maven-central.storage-download.googleapis.com/maven2")
            content { includeGroupByRegex(".*") }
        }
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        // Keep this mirror first: AndroidX remains available from Google's repository,
        // while Maven Central artifacts (for example jsr305) use the Google-hosted mirror.
        maven {
            name = "GoogleMavenCentralMirror"
            url = uri("https://maven-central.storage-download.googleapis.com/maven2")
            content { includeGroupByRegex(".*") }
        }
        google()
        mavenCentral()
    }
}

rootProject.name = "JustPay"
include(":app")
