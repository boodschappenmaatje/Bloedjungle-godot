import {build} from 'esbuild';
import fs from 'node:fs/promises';
await build({entryPoints:['src.js'],bundle:true,format:'esm',minify:true,legalComments:'linked',outfile:'viewer_app.js'});
const code=await fs.readFile('viewer_app.js','utf8');
await fs.writeFile('viewer_app.js',code.replace(/[\t ]+$/gm,''));
