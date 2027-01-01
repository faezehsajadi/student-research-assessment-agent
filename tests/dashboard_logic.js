// Test the exported offline dashboard script using a lightweight DOM fixture.
// This is not a browser rendering test.
const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict");
// This extracts only exact sections of the trusted, locally generated synthetic
// report. It is not an HTML parser, sanitizer, or security boundary. Do not feed
// an external/student HTML document to this test or to vm.runInNewContext.
function extractFixtureSection(html, openingTag) {
 const closingTag="</script>";
 const start=html.indexOf(openingTag);
 assert.ok(start>=0,"Missing expected fixture section: "+openingTag);
 const contentStart=start+openingTag.length;
 assert.equal(html.indexOf(openingTag,contentStart),-1,"Duplicate fixture section: "+openingTag);
 const end=html.indexOf(closingTag,contentStart);
 assert.ok(end>contentStart,"Missing or empty fixture section: "+openingTag);
 return html.slice(contentStart,end);
}
const executableTag="<script>";
const dataTag='<script id="review-data" type="application/json">';
assert.equal(extractFixtureSection(executableTag+"\nfixture\n</script>",executableTag),"\nfixture\n");
assert.equal(extractFixtureSection(dataTag+'{"fixture":true}</script>',dataTag),'{"fixture":true}');
assert.throws(()=>extractFixtureSection("",executableTag),/Missing expected fixture section/);
assert.throws(()=>extractFixtureSection("<SCRIPT>fixture</SCRIPT>",executableTag),/Missing expected fixture section/);
assert.throws(()=>extractFixtureSection(executableTag+"fixture",executableTag),/Missing or empty fixture section/);
assert.throws(()=>extractFixtureSection(executableTag+"</script>",executableTag),/Missing or empty fixture section/);
assert.throws(()=>extractFixtureSection(executableTag+"a</script>"+executableTag+"b</script>",executableTag),/Duplicate fixture section/);
const report=fs.readFileSync("examples/reports/inconsistent/review.html","utf8");
const source=extractFixtureSection(report,executableTag);
const data=extractFixtureSection(report,dataTag);
function field(obj){return Object.assign({handlers:{},addEventListener(k,fn){this.handlers[k]=fn;}},obj)}
const scores=Array.from({length:11},(_,i)=>field({value:"",max:"10",validity:{valid:true},dataset:{id:"c"+i}}));
const rows=["confirmed","missing","inconsistent"].map(status=>({dataset:{status},hidden:false}));
const approve=field({checked:false}), button=field({disabled:true}), total={textContent:""}, filter=field({});
const elements={"review-data":{textContent:data},approve,export:button,total,filter};
let blob,clicked=false;
const document={getElementById:(k)=>elements[k],querySelectorAll:(k)=>k===".score"?scores:rows,createElement:()=>({click:()=>{clicked=true;}})};
const URL={createObjectURL:(b)=>{blob=b;return "blob:fixture";},revokeObjectURL:()=>{}};
vm.runInNewContext(source,{document,URL,Blob,setTimeout:(fn)=>fn(),Number,JSON});
assert.equal(button.disabled,true);
filter.handlers.change({target:{value:"inconsistent"}});
assert.deepEqual(rows.map(r=>r.hidden),[true,true,false]);
scores.forEach(x=>{x.value="1";x.handlers.input();});
assert.equal(button.disabled,true);
approve.checked=true;approve.handlers.change();
assert.equal(button.disabled,false);
button.handlers.click();
assert.equal(clicked,true);
blob.text().then(csv=>{
 assert.match(csv,/criterion_id,approved_points,max_points,approval/);
 assert.equal(csv.trim().split("\n").length,12);
 scores[0].value="2";scores[0].handlers.input();
 assert.equal(approve.checked,false);assert.equal(button.disabled,true);
 console.log("PASS: dashboard JavaScript logic (mock DOM), filters, approval gate, export content and approval reset.");
}).catch(e=>{console.error(e);process.exitCode=1;});
