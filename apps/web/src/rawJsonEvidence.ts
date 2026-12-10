// Locate values in an already verified canonical JSON document without converting
// numbers to JavaScript doubles. Python's 1.0 and integers above 2^53 must retain
// their exact captured digest representation.
export function rawJsonEvidence(source: string, path: Array<string | number>): string {
  if (source.length > 2 * 1024 * 1024) throw new Error("Evidence too large.");
  type Node = { start: number; end: number; children: Map<string | number, Node> };
  let offset = 0, count = 0;
  const space = () => { while (/\s/.test(source[offset] ?? "")) offset++; };
  const string = () => {
    const start = offset++;
    while (offset < source.length) {
      const character = source[offset++];
      if (character === "\\") offset++;
      else if (character === '"') return source.slice(start, offset);
    }
    throw new Error("Incomplete JSON string.");
  };
  const scan = (depth: number): Node => {
    if (depth > 40 || ++count > 100_000) throw new Error("Evidence nesting exceeded.");
    space();
    const node: Node = { start: offset, end: offset, children: new Map() };
    const opening = source[offset];
    if (opening === "{" || opening === "[") {
      offset++;
      const closing = opening === "{" ? "}" : "]";
      let index = 0;
      space();
      while (source[offset] !== closing) {
        let key: string | number = index++;
        if (opening === "{") {
          if (source[offset] !== '"') throw new Error("Invalid object key.");
          key = JSON.parse(string()) as string;
          space();
          if (source[offset++] !== ":") throw new Error("Invalid object separator.");
        }
        if (node.children.has(key)) throw new Error("Duplicate object key.");
        node.children.set(key, scan(depth + 1));
        space();
        if (source[offset] === closing) break;
        if (source[offset++] !== ",") throw new Error("Invalid value separator.");
        space();
      }
      offset++;
    } else if (opening === '"') string();
    else {
      while (offset < source.length && !/[\s,}\]]/.test(source[offset])) offset++;
      if (offset === node.start) throw new Error("Missing JSON value.");
    }
    node.end = offset;
    return node;
  };
  let node = scan(0);
  space();
  if (offset !== source.length) throw new Error("Trailing JSON data.");
  for (const key of path) {
    const child = node.children.get(key);
    if (!child) throw new Error("Evidence value is unavailable.");
    node = child;
  }
  return source.slice(node.start, node.end);
}
