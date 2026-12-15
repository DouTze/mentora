// The handout check's view of what renders (backend app/reading/gates.py): reads a JSON array of texts on stdin and
// writes, for each, the formulas RichText would show in red and the "$" it would leave as plain text.
import { mathProblems } from "../src/components/RichText";

const texts: string[] = JSON.parse(await Bun.stdin.text());
process.stdout.write(JSON.stringify(texts.map((t) => mathProblems(t))));
