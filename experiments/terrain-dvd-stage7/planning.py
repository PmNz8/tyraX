"""Independent S5 scheduler experiments. Keep the actual leases and publication protocol."""
from compose7 import edit


def apply(d, host=False):
    if not host:
        edit(d,"bootstrap.inc",("longRun=longFlag==1;", "policy7=unsigned(longFlag);longRun=false;"))
    edit(d,"qcut.hpp",
         ("bool admissibleMerge(unsigned);", """inline unsigned policy7=0;
bool admissibleMerge(unsigned);"""),
         ("bool splitFits(unsigned,const qdvd::View&);", """bool splitFits(unsigned,const qdvd::View&);
bool cachedFit7(unsigned,const qdvd::View&);"""),
         ("if(hasChildren(n) && wantsSplit(n) && qdvd_game::eligibleSplit(n)){",
          "if(hasChildren(n) && wantsSplit(n) && ((qdvd_game::policy7&2) || qdvd_game::eligibleSplit(n))){"),
         ("      const bool geometryFits=l.fits(stats.visible-parent+children);", """      // Keep birth through an eligibility pause. Charge speculative demand
      // less when the visible surface still needs a split.
      if(qdvd_game::policy7&2){
        if(!visibleDraw(n,v,mask))rank=.02f*rank/(1.f+rank);
        else rank*=1.f+.002f*float(std::min(age,uint32_t(300)));
      }
      const bool geometryFits=l.fits(stats.visible-parent+children);"""),
         ("      if(qdvd_game::queryDeferred()){o.waiting=true;break;}", """      if(qdvd_game::queryDeferred()){
        // Probe at most four ready certificates without stealing the journal.
        if(qdvd_game::policy7&1)for(unsigned j=i+1;j<o.splitCount && j<=i+4;++j){
          const auto& b=o.splits[j];
          if(b.flag && qdvd_game::cachedFit7(b.id,v)){
            o.split=change(Kind::Split,b.id,b.priority);return;
          }
        }
        o.waiting=true;break;
      }"""))
    edit(d,"proof.inc",
         ("inline bool exceedsSplitSlots(unsigned target) {", "inline bool countSplitSlots(unsigned target) {"),
         ("inline bool checkQuery(QueryKey key,const qdvd::View& view){", """// The necessary slot bound depends only on the current cut, permanent
// root and topology. All full resource proofs still include every lease.
inline bool exceedsSplitSlots(unsigned target){
  if(!(policy7&1))return countSplitSlots(target);
  struct Bound{unsigned target,revision;bool denied;};
  static Bound table[64]{};
  auto& e=table[target&63];const unsigned rev=store.cut.revision();
  if(!rev || e.target!=target || e.revision!=rev)e={target,rev,countSplitSlots(target)};
  return e.denied;
}
inline bool cachedFit7(unsigned n,const qdvd::View& v){
  const QueryKey key{Query::Split,n,0};
  for(auto& e:proofCache[(n*11u+unsigned(Query::Split))&(proofSets-1)])
    if(e.revision==resourceRevision && e.key==key && !e.proof.overflow && affordable(e.proof,v))
      return true;
  return false;
}
inline bool checkQuery(QueryKey key,const qdvd::View& view){"""))
    edit(d,"transaction.inc",
         ("ticks()-prepBegin<sliceDeadline", "ticks()-prepBegin<((policy7&4)?486605u:sliceDeadline)"))
