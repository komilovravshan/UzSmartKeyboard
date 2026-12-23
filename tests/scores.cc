#include "lm/model.hh"
#include <iostream>
#include <sstream>
#include <vector>
using namespace std;using namespace lm::ngram;
int main(int argc,char**argv){
 Model m(argv[1]);cout<<"ready"<<endl;
 string line;
 while(getline(cin,line)){
 istringstream in(line);string w; State s=m.BeginSentenceState(), next;
 while(in>>w && w!="|"){m.Score(s,m.GetVocabulary().Index(w),next);s=next;}
 while(in>>w){auto i=m.GetVocabulary().Index(w); auto r=m.FullScore(s,i,next);cout<<r.prob<<" "<<int(r.ngram_length)<<" ";}
 cout<<endl;
 }
}
