// Web Worker entry for the layout worker bundle.
import { createLayoutWorker, type ToWorker } from "./worker.ts";

const handleMessage = createLayoutWorker((msg, transfer) => postMessage(msg, { transfer }));
self.onmessage = (e: MessageEvent<ToWorker>) => handleMessage(e.data);
