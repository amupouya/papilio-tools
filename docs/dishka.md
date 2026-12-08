# Dishka

Use [`SettingsProvider(settings)`](settings.md#dishka) to register one
validated settings instance at application scope. It works with sync and
async Dishka containers and does not reload the snapshot.

Run discovery at setup and register the resulting instances or factories
through your application's provider. If you inject a shared executor,
its owner remains responsible for creating and closing it.

Providers for file handlers and caches live in their respective packages.
See the [migration guide](migration.md) for their current paths.
