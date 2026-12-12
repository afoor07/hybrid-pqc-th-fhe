--------------------------- MODULE ThresholdDecryption ---------------------------
EXTENDS Integers, FiniteSets

CONSTANTS Nodes, Threshold, FaultyNodes

VARIABLES 
    messages,
    decrypted,
    faulty_behavior

TypeOK == 
    /\ messages \subseteq Nodes 
    /\ decrypted \in BOOLEAN
    /\ faulty_behavior \subseteq Nodes

Init ==
    /\ messages = {}
    /\ decrypted = FALSE
    /\ faulty_behavior = {}

SendShare(i) == 
    /\ i \in Nodes \ faulty_behavior
    /\ messages' = messages \cup {i}
    /\ UNCHANGED <<decrypted, faulty_behavior>>

ByzantineFault ==
    /\ ~decrypted
    /\ Cardinality(faulty_behavior) < (Cardinality(Nodes) - Threshold + 1)
    /\ \E i \in Nodes :
        /\ i \notin faulty_behavior
        /\ faulty_behavior' = faulty_behavior \cup {i}
        /\ UNCHANGED <<messages, decrypted>>

Decrypt ==
    /\ ~decrypted
    /\ Cardinality(messages \ (FaultyNodes \cup faulty_behavior)) >= Threshold
    /\ decrypted' = TRUE
    /\ UNCHANGED <<messages, faulty_behavior>>

Next ==
    \/ \E i \in Nodes : SendShare(i)
    \/ ByzantineFault
    \/ Decrypt

Spec == Init /\ [][Next]_<<messages, decrypted, faulty_behavior>>

ThresholdInvariant ==
    decrypted => Cardinality(messages \ (FaultyNodes \cup faulty_behavior)) >= Threshold
=============================================================================
