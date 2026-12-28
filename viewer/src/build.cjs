// build.cjs <node_modules> : viewer.js を1ファイルにまとめ直す。three r180 と esbuild が必要
const path=require('path'),nm=path.resolve(process.argv[2]);process.env.NODE_PATH=nm;
require(path.join(nm,'esbuild')).buildSync({entryPoints:[path.join(__dirname,'viewer.js')],bundle:true,minify:true,nodePaths:[nm],outfile:process.argv[3]||path.join(__dirname,'../viewer.js')});
