"""Common English words. They never count as facts from the code when judging an answer."""

COMMON = set(
    """
a about above across after again against all almost alone along already also although always am among an and another any
anyone anything anyway are around as ask asked at away back be became because become been before began begin behind being
below best better between both but by call called came can cannot case certain change changed changes clear come comes
could day days did different do does doing done down during each early either else end enough even ever every example
fact far few find first five for found four from full gave get gets getting give given go goes going gone good got great
had has have having he help her here him his how however i idea if important in instead into is it its itself just keep
kind knew know known large last later least left less let like line lines little long look looking lot lots made main
make makes making many may me mean means might more most much must my need needed needs never new next no not nothing
now number of off often old on once one only open or order other others our out over own part parts people place placeholder
point put quite rather really replace right said same say says see seem seemed set several she should show showed shown
side simple since small so some something sometimes soon start started still such sure take taken tell than that the
their them then there these they thing things think this those though three through time times to together too took
try trying turn two under until up upon us use used uses using usually very want wanted was way ways we well went were
what when where whether which while who whole why will with within without word words work worked working works would
write writing wrote yes yet you your yours answer answers candidate said question questions thanks thank okay ok yeah
hello hi sorry please also basically actually really just like stuff thing things maybe probably think thought guess
know mean pretty quite lot bit little sure fine good bad nice project projects code coding program programs file files
built build building wrote written make made create created simple feature features part done first second third
""".split()
)

# Generic software words: they appear in most repositories, so naming them shows no knowledge of this one.
GENERIC_TECH = set(
    """
input inputs output outputs error errors handling handle handles handled data result results user users value values
function functions method methods class classes object objects logic business architecture modular modules module design
designed layer layers layered service services system systems performance scalable scale scaling efficient efficiency
reliable robust clean maintain maintainable maintenance quality standard industry practice practices approach process
processes processing return returns returned request requests response responses api apis server servers client clients
database databases test tests tested testing case cases thoroughly separation concerns concern code main structure
structured component components framework frameworks library libraries tool tools feature features application app
model models controller controllers view views interface interfaces implementation implemented implement version
optimize optimized optimization fast faster secure security proper properly correct correctly consistent consistency
check checks checked validation validate valid invalid edge memory storage store stored save saved load loaded read
write written file files list lists array arrays string strings number numbers integer type types field fields key keys
render rendering loop loops state states event events text entry entries argument arguments args move moved path paths
connection connections level levels dispatch dispatching dispatcher address required update updates updated delete deleted
deletes exception exceptions route routes routing router headers header exit pattern patterns parser parse parsing cli
counter counters real query queries handler handlers message messages payload payloads request endpoint endpoints
abstraction abstractions boundary pipeline pipelines orchestrate layered factory dependency dependencies wire wiring
config configuration environment variable variables setting settings default defaults option options flag flags
instance instances object call calls caller callback callbacks run runs running runtime time times step steps
format formats formatting output return value index indexes indices schema schemas transaction transactions
migration migrations precision accuracy fault tolerance resilient resilience robustness idempotent atomic
cadence frame frames simulation logic flow flows control controls input device devices user interaction
""".split()
)
