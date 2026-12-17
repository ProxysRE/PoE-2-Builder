function parseGeneratedSkills(text, fileName) {
  // Read only literal tables from generated source; no Lua execution.
  const sourceRows=[];
  function tableAt(s, start) {
    let pos=start;
    function space(){while(pos<s.length){const m=s.slice(pos,pos+2);if(/\s/.test(s[pos]))pos++;else if(m==="--"){while(pos<s.length&&s[pos]!=="\n")pos++;}else break;}}
    function expect(c){space();if(s[pos]!==c)throw Error(`Expected ${c} at ${pos}: ${s.slice(pos,pos+60)}`);pos++;}
    function str(){const q=s[pos++];let value="";while(pos<s.length){let c=s[pos++];if(c===q)return value;if(c==="\\"){const d=s[pos++];value+=({n:"\n",r:"\r",t:"\t",'"':'"',"'":"'",'\\':'\\'})[d]??d;}else value+=c;}throw Error("Unterminated string");}
    function value(){space();if(s[pos]==="{")return table();if(s[pos]==='"'||s[pos]==="'")return str();let n=s.slice(pos).match(/^-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?/);if(n){pos+=n[0].length;return Number(n[0]);}let k=s.slice(pos).match(/^[A-Za-z_]\w*/);if(k){pos+=k[0].length;if(k[0]==="true")return true;if(k[0]==="false")return false;if(k[0]==="nil")return null;}throw Error(`Unsupported literal at ${pos}: ${s.slice(pos,pos+80)}`);}
    function table(){expect("{");const out={};let implicit=1;while(true){space();if(s[pos]==="}"){pos++;return out;}let key;if(s[pos]==="["){pos++;key=value();expect("]");expect("=");}else{let m=s.slice(pos).match(/^([A-Za-z_]\w*)\s*=/);if(m){key=m[1];pos+=m[0].length;}else key=implicit++;}if(Object.hasOwn(out,key))throw Error(`Duplicate literal key ${key}`);out[key]=value();space();if(s[pos]===","||s[pos]===";")pos++;else if(s[pos]!=="}")throw Error(`Expected delimiter at ${pos}: ${s.slice(pos,pos+60)}`);}}
    return {parsed:table(),end:pos};
  }
  function fieldLine(s, key, depth) {
    const m=new RegExp("^"+"\\t".repeat(depth)+key+" = ","m").exec(s);return m?m.index+m[0].length:null;
  }
  function getTable(s,key,depth){const j=fieldLine(s,key,depth);return j===null?null:tableAt(s,j).parsed;}
  function getScalar(s,key,depth){const j=fieldLine(s,key,depth);if(j===null)return null;const token=s.slice(j).match(/^(?:"((?:\\.|[^"\\])*)"|(-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)|(true|false))(?=\s*[,}])/);if(!token)return null;return token[1]!==undefined?token[1]:token[2]!==undefined?Number(token[2]):token[3]==="true";}
  function arr(t){return Object.entries(t??{}).filter(([k])=>/^[1-9]\d*$/.test(k)).sort((a,b)=>a[0]-b[0]).map(x=>x[1]);}
  function convertLevels(t){const out={};for(const [k,v] of Object.entries(t??{})){if(!v||typeof v!=="object")throw Error(`invalid level ${k}`);const values=arr(v);const fields=Object.fromEntries(Object.entries(v).filter(([k])=>!/^[1-9]\d*$/.test(k)));if(fields.statInterpolation)fields.statInterpolation=arr(fields.statInterpolation);if(values.length)fields.values=values;out[k]=fields;}return out;}
  const wanted=["baseEffectiveness","incrementalEffectiveness","damageIncrementalEffectiveness","statDescriptionScope"];
  for(const m of text.matchAll(/^skills\["([^"]+)"\] = \{\n([\s\S]*?)^\}/gm)){
    const [_,id,b]=m;
    const modes=[];
    const p=fieldLine(b,"statSets",1);
    if(p!==null){
      const ss=b.slice(p);let modeMatches=[...ss.matchAll(/^\t\t\[(\d+)\] = \{\n([\s\S]*?)^\t\t\},/gm)];
      for(const mo of modeMatches){
        const n=Number(mo[1]),v=mo[2];
        const mode={id:n,label:getScalar(v,"label",3),stats:arr(getTable(v,"stats",3)),constantStats:arr(getTable(v,"constantStats",3)).map(arr),levels:convertLevels(getTable(v,"levels",3)),baseFlags:getTable(v,"baseFlags",3)??{},addFlags:getTable(v,"addFlags",3)??{}};
        for(const k of wanted){const x=getScalar(v,k,3);if(x!==null)mode[k]=x;}
        mode.customMap=fieldLine(v,"statMap",3)!==null;mode.customMods=fieldLine(v,"baseMods",3)!==null;mode.customDamage=fieldLine(v,"preDamageFunc",3)!==null;
        modes.push(mode);
      }
    }
    const row={id,source:fileName,name:getScalar(b,"name",1),castTime:getScalar(b,"castTime",1),levels:convertLevels(getTable(b,"levels",1)),quality:arr(getTable(b,"qualityStats",1)).map(x=>[x[1],x[2],arr(x[3])]),altQuality:arr(getTable(b,"altQualityStats",1)).map(x=>[x[1],x[2],arr(x[3])]),weapons:Object.keys(getTable(b,"weaponTypes",1)??{}),modes};
    sourceRows.push(row);
  }
  return sourceRows;
}
if(require.main===module){const fs=require("fs"),path=require("path");const dir=process.argv[2];if(!dir)throw Error("pass PoB src/Data/Skills directory");for(const file of ["act_str","act_dex","act_int","other","minion","spectre","sup_str","sup_dex","sup_int"]) {const filename=file+".lua";for(const row of parseGeneratedSkills(fs.readFileSync(path.join(dir,filename),"utf8"),filename))console.log(JSON.stringify(row));}}
module.exports={parseGeneratedSkills};

