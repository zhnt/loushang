from loushang.plugin.provider_runtime import (
    CapabilityBundleValue,
    CapabilityFacetBinding,
)


class Echo:
    closed = False

    async def run_prompt(self, prompt: str) -> str:
        if self.closed:
            raise RuntimeError("Adapter closed")
        return prompt

    def close(self) -> None:
        self.closed = True


class Factory:
    retired = False

    def __call__(self) -> Echo:
        if self.retired:
            raise RuntimeError("Provider retired")
        return Echo()


def create_provider(context):
    return CapabilityBundleValue((CapabilityFacetBinding("factory", Factory()),))


def dispose_provider(bundle):
    bundle.require("factory").retired = True
