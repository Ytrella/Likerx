package lab.connect.embedqueue;
/** API boundary for an independently verified local encoder; no tokenization in this queue. */
interface Encoder {String fingerprint(); float[][] encode(String[] texts) throws Exception;}
