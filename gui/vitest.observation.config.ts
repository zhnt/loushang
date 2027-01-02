// Local opt-in acceptance. The default Vitest routes stay unchanged.
import config from "./vitest.config.ts";
export default { ...config, test: { ...config.test, include: ["tests/observation.probe.tsx"] } };
