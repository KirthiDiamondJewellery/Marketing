// node quantize.mjs in.glb out.glb : KHR_mesh_quantization (no decoder needed; three.js GLTFLoader supports it natively)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { quantize, dedup, prune } from '@gltf-transform/functions';
const [,, inp, out] = process.argv;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(inp);
await doc.transform(dedup({ keepUniqueNames: true }), prune(), quantize({ quantizePosition: 16, quantizeNormal: 8, quantizeTexcoord: 16 }));
await io.write(out, doc);
