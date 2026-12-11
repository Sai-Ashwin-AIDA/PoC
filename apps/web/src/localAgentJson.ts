/** Strict bounded DTO JSON, including duplicate-key rejection before validation. */
export function parseLocalJson(text: string, limits: {depth?: number; arrayItems?: number} = {}): unknown {
  let index = 0;
  function space() { while (/[ \t\r\n]/.test(text[index] ?? "\0")) index++; }
  function string(): string {
    const start=index++;
    let escaped=false;
    for (;index<text.length;index++) {
      const ch=text[index];
      if (!escaped && ch === '"') {
        index++; const result=JSON.parse(text.slice(start,index)) as string;
        for (const point of result) { const n=point.codePointAt(0)!; if (n>=0xd800 && n<=0xdfff) throw new Error("Invalid Unicode."); }
        return result;
      }
      if (!escaped && ch === "\\") escaped=true; else escaped=false;
    }
    throw new Error("Invalid JSON string.");
  }
  function value(depth: number): unknown {
    if (depth>(limits.depth ?? 12)) throw new Error("JSON depth exceeded.");
    space(); const ch=text[index];
    if (ch === '"') return string();
    if (ch === "{") {
      index++; space();
      const row: Record<string,unknown> = Object.create(null);
      if (text[index] === "}") { index++; return row; }
      for (let count=0;count<128;count++) {
        space(); if (text[index] !== '"') throw new Error("Invalid object key.");
        const key=string(); space();
        if (Object.hasOwn(row,key) || text[index++] !== ":") throw new Error("Duplicate or invalid field.");
        row[key]=value(depth+1); space();
        const end=text[index++];
        if (end === "}") return row;
        if (end !== ",") throw new Error("Invalid object.");
      }
      throw new Error("Object bound exceeded.");
    }
    if (ch === "[") {
      index++; space(); const values: unknown[]=[];
      if (text[index] === "]") { index++; return values; }
      for (let count=0;count<(limits.arrayItems ?? 512);count++) {
        values.push(value(depth+1)); space();
        const end=text[index++];
        if (end === "]") return values;
        if (end !== ",") throw new Error("Invalid array.");
      }
      throw new Error("Array bound exceeded.");
    }
    for (const [literal,result] of [["true",true],["false",false],["null",null]] as const) {
      if (text.startsWith(literal,index)) { index+=literal.length; return result; }
    }
    const number=/^-?(?:0|[1-9][0-9]*)/.exec(text.slice(index))?.[0];
    if (!number) throw new Error("Invalid JSON value.");
    index+=number.length;
    const numeric=Number(number);
    if (!Number.isSafeInteger(numeric) || /[.eE]/.test(text[index] ?? "\0")) throw new Error("Invalid strict integer.");
    return numeric;
  }
  const result=value(0); space();
  if (index !== text.length) throw new Error("Trailing JSON data.");
  return result;
}

export async function readLocalResponse(response: Response, limits: {depth?: number; arrayItems?: number} = {}): Promise<unknown> {
  if (response.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !== "application/json") throw new Error("Invalid response media type.");
  const reader=response.body?.getReader();
  if (!reader) throw new Error("No response body.");
  const chunks: Uint8Array[]=[]; let size=0;
  try {
    while (true) {
      const part=await reader.read(); if (part.done) break;
      size+=part.value.byteLength;
      if (size>4*1024*1024) throw new Error("Response bound exceeded.");
      chunks.push(part.value);
    }
  } catch (error) { await reader.cancel(); throw error; }
  finally { reader.releaseLock(); }
  const all=new Uint8Array(size); let offset=0;
  for (const chunk of chunks) { all.set(chunk,offset); offset+=chunk.byteLength; }
  return parseLocalJson(new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(all),limits);
}
