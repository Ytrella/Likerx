package app.likerx.local;

import java.util.Locale;
import java.util.regex.Pattern;

// Tesseract confidence is a score, not a calibrated probability.
final class OcrFilter {
  private static final Pattern WORD=Pattern.compile("[А-Яа-яЁё]{2,}|[A-Za-z]{2,}");
  static String accept(String text,int mean,int[] confidence){
    if(text==null||mean<75||confidence==null)return "";
    String[] tokens=text.trim().split("\\s+");
    if(tokens.length!=confidence.length)return "";
    StringBuilder out=new StringBuilder();
    int letters=0,kept=0;
    for(int i=0;i<tokens.length;i++){
      if(confidence[i]<80)continue;
      String w=tokens[i].replaceAll("^[^а-яА-ЯёЁa-zA-Z]+|[^а-яА-ЯёЁa-zA-Z]+$","");
      String key=w.toLowerCase(Locale.ROOT);
      if(!WORD.matcher(w).matches()||key.matches(".*(.)\\1\\1.*")||
         !key.matches(".*[аеёиоуыэюяaeiouy].*")||key.chars().distinct().count()<2)continue;
      out.append(w).append(' ');letters+=w.length();kept++;
    }
    return kept>=2&&letters>=7&&kept*2>=tokens.length?out.toString().trim():"";
  }
}
