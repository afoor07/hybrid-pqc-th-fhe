---- MODULE ThresholdDecryption_TTrace_1797015199 ----
EXTENDS ThresholdDecryption, Sequences, TLCExt, ThresholdDecryption_TEConstants, Toolbox, Naturals, TLC

_expression ==
    LET ThresholdDecryption_TEExpression == INSTANCE ThresholdDecryption_TEExpression
    IN ThresholdDecryption_TEExpression!expression
----

_trace ==
    LET ThresholdDecryption_TETrace == INSTANCE ThresholdDecryption_TETrace
    IN ThresholdDecryption_TETrace!trace
----

_inv ==
    ~(
        TLCGet("level") = Len(_TETrace)
        /\
        messages = ({})
        /\
        decrypted = (FALSE)
        /\
        faulty_behavior = ({n1, n2, n3, n4, n5})
    )
----

_init ==
    /\ decrypted = _TETrace[1].decrypted
    /\ messages = _TETrace[1].messages
    /\ faulty_behavior = _TETrace[1].faulty_behavior
----

_next ==
    /\ \E i,j \in DOMAIN _TETrace:
        /\ \/ /\ j = i + 1
              /\ i = TLCGet("level")
        /\ decrypted  = _TETrace[i].decrypted
        /\ decrypted' = _TETrace[j].decrypted
        /\ messages  = _TETrace[i].messages
        /\ messages' = _TETrace[j].messages
        /\ faulty_behavior  = _TETrace[i].faulty_behavior
        /\ faulty_behavior' = _TETrace[j].faulty_behavior

\* Uncomment the ASSUME below to write the states of the error trace
\* to the given file in Json format. Note that you can pass any tuple
\* to `JsonSerialize`. For example, a sub-sequence of _TETrace.
    \* ASSUME
    \*     LET J == INSTANCE Json
    \*         IN J!JsonSerialize("ThresholdDecryption_TTrace_1797015199.json", _TETrace)

=============================================================================

 Note that you can extract this module `ThresholdDecryption_TEExpression`
  to a dedicated file to reuse `expression` (the module in the 
  dedicated `ThresholdDecryption_TEExpression.tla` file takes precedence 
  over the module `ThresholdDecryption_TEExpression` below).

---- MODULE ThresholdDecryption_TEExpression ----
EXTENDS ThresholdDecryption, Sequences, TLCExt, ThresholdDecryption_TEConstants, Toolbox, Naturals, TLC

expression == 
    [
        \* To hide variables of the `ThresholdDecryption` spec from the error trace,
        \* remove the variables below.  The trace will be written in the order
        \* of the fields of this record.
        decrypted |-> decrypted
        ,messages |-> messages
        ,faulty_behavior |-> faulty_behavior
        
        \* Put additional constant-, state-, and action-level expressions here:
        \* ,_stateNumber |-> _TEPosition
        \* ,_decryptedUnchanged |-> decrypted = decrypted'
        
        \* Format the `decrypted` variable as Json value.
        \* ,_decryptedJson |->
        \*     LET J == INSTANCE Json
        \*     IN J!ToJson(decrypted)
        
        \* Lastly, you may build expressions over arbitrary sets of states by
        \* leveraging the _TETrace operator.  For example, this is how to
        \* count the number of times a spec variable changed up to the current
        \* state in the trace.
        \* ,_decryptedModCount |->
        \*     LET F[s \in DOMAIN _TETrace] ==
        \*         IF s = 1 THEN 0
        \*         ELSE IF _TETrace[s].decrypted # _TETrace[s-1].decrypted
        \*             THEN 1 + F[s-1] ELSE F[s-1]
        \*     IN F[_TEPosition - 1]
    ]

=============================================================================



Parsing and semantic processing can take forever if the trace below is long.
 In this case, it is advised to uncomment the module below to deserialize the
 trace from a generated binary file.

\*
\*---- MODULE ThresholdDecryption_TETrace ----
\*EXTENDS ThresholdDecryption, IOUtils, ThresholdDecryption_TEConstants, TLC
\*
\*trace == IODeserialize("ThresholdDecryption_TTrace_1797015199.bin", TRUE)
\*
\*=============================================================================
\*

---- MODULE ThresholdDecryption_TETrace ----
EXTENDS ThresholdDecryption, ThresholdDecryption_TEConstants, TLC

trace == 
    <<
    ([messages |-> {},decrypted |-> FALSE,faulty_behavior |-> {}]),
    ([messages |-> {},decrypted |-> FALSE,faulty_behavior |-> {n1}]),
    ([messages |-> {},decrypted |-> FALSE,faulty_behavior |-> {n1, n2}]),
    ([messages |-> {},decrypted |-> FALSE,faulty_behavior |-> {n1, n2, n3}]),
    ([messages |-> {},decrypted |-> FALSE,faulty_behavior |-> {n1, n2, n3, n4}]),
    ([messages |-> {},decrypted |-> FALSE,faulty_behavior |-> {n1, n2, n3, n4, n5}])
    >>
----


=============================================================================

---- MODULE ThresholdDecryption_TEConstants ----
EXTENDS ThresholdDecryption

CONSTANTS n1, n2, n3, n4, n5

=============================================================================

---- CONFIG ThresholdDecryption_TTrace_1797015199 ----
CONSTANTS
    Nodes = { n1 , n2 , n3 , n4 , n5 }
    Threshold = 3
    FaultyNodes = { n3 }
    n1 = n1
    n5 = n5
    n4 = n4
    n3 = n3
    n2 = n2

INVARIANT
    _inv

CHECK_DEADLOCK
    \* CHECK_DEADLOCK off because of PROPERTY or INVARIANT above.
    FALSE

INIT
    _init

NEXT
    _next

CONSTANT
    _TETrace <- _trace

ALIAS
    _expression
=============================================================================
\* Generated on Fri Dec 11 18:53:20 UTC 2026