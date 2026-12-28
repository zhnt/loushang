from loushang.plugin.provider_runtime import (
    CapabilityBundleValue,
    CapabilityFacetBinding,
)


class Upper:
    closed = False

    async def run_prompt(self, prompt: str) -> str:
        if self.closed:
            raise RuntimeError("Adapter closed")
        return prompt.upper()

    def close(self) -> None:
        self.closed = True


class Factory:
    retired = False

    def __call__(self) -> Upper:
        if self.retired:
            raise RuntimeError("Provider retired")
        return Upper()


def create_provider(context):
    return CapabilityBundleValue((CapabilityFacetBinding("factory", Factory()),))


def dispose_provider(bundle):
    bundle.require("factory").retired = True
