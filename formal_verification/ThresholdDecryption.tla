--------------------------- MODULE ThresholdDecryption ---------------------------
EXTENDS Integers, FiniteSets

CONSTANTS Nodes, Threshold, FaultyNodes

VARIABLES 
    messages,
    decrypted,
    faulty_behavior,
    round_number

TypeOK == 
    /\ messages \subseteq Nodes 
    /\ decrypted \in BOOLEAN
    /\ faulty_behavior \subseteq Nodes
    /\ round_number \in Nat

Init ==
    /\ messages = {}
    /\ decrypted = FALSE
    /\ faulty_behavior = {}
    /\ round_number = 0

SendShare(i) == 
    /\ i \in Nodes \ faulty_behavior
    /\ messages' = messages \cup {i}
    /\ UNCHANGED <<decrypted, faulty_behavior, round_number>>

ByzantineFault ==
    /\ ~decrypted
    /\ Cardinality(faulty_behavior) < 1
    /\ \E i \in Nodes :
        /\ i \notin faulty_behavior
        /\ faulty_behavior' = faulty_behavior \cup {i}
        /\ UNCHANGED <<messages, decrypted, round_number>>

Decrypt ==
    /\ ~decrypted
    /\ Cardinality(messages \ (FaultyNodes \cup faulty_behavior)) >= Threshold
    /\ decrypted' = TRUE
    /\ round_number' = round_number + 1
    /\ UNCHANGED <<messages, faulty_behavior>>

Next ==
    \/ \E i \in Nodes : SendShare(i)
    \/ ByzantineFault
    \/ Decrypt

\* Strong fairness: если Decrypt включён бесконечно часто, он eventually сработает
Spec == Init 
        /\ [][Next]_<<messages, decrypted, faulty_behavior, round_number>>
        /\ SF_<<messages, decrypted, faulty_behavior, round_number>>(Decrypt)

\* Safety
ThresholdInvariant ==
    decrypted => Cardinality(messages \ (FaultyNodes \cup faulty_behavior)) >= Threshold

\* Liveness
LivenessInvariant ==
    (Cardinality(Nodes \ (FaultyNodes \cup faulty_behavior)) >= Threshold)
    => <>decrypted
=============================================================================
