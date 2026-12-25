from loushang.plugin import capability_provider, plugin_definition


@plugin_definition
def declare(builder):
    builder.add(
        capability_provider(
            capability="coding.workflow",
            provider_id="org.loushang.workflow/upper",
            contribution_id="workflow-provider",
            implementation_version=1,
            facets=("factory",),
            contract=1,
            factory="provider.py:create_provider",
            disposer="provider.py:dispose_provider",
        )
    )
