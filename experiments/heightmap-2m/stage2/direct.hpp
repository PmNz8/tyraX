// Resident H2 has exactly one tree. Store each node at its breadth-first
// ordinal. Split masks never exist on level zero. Corner flags do.
template<int Minimum>
class NodeBytes {
  using Key=std::uint64_t;
  static constexpr int countTo(int depth){return ((1u<<(2*depth))-1)/3;}
  static constexpr int sizeLimit=countTo(LevelCount-Minimum);
  static constexpr std::uint8_t absent=255;
  struct Value {std::uint8_t second=absent;};
  std::vector<Value> bytes=std::vector<Value>(sizeLimit);
  std::vector<Key> occupied;
  static unsigned index(Key key) {
    const unsigned depth=RootLevel-unsigned(key>>48);
    return countTo(depth)+((unsigned(key>>24)&0xffffffU)<<depth)+(unsigned(key)&0xffffffU);
  }
 public:
  void reserve(unsigned) {occupied.reserve(128);}
  unsigned size()const{return occupied.size();}
  void clear(){
    for(Key k:occupied)bytes[index(k)].second=absent;
    occupied.clear();
  }
  std::uint8_t& operator[](Key k){
    auto& value=bytes[index(k)].second;
    if(value==absent){occupied.push_back(k);value=0;}
    return value;
  }
  void erase(Key k){
    auto& value=bytes[index(k)].second;
    if(value==absent)return;
    value=absent;
    auto it=std::find(occupied.begin(),occupied.end(),k);
    *it=occupied.back(); occupied.pop_back();
  }
  const Value* find(Key k)const {
    if(Minimum && (k>>48)<Minimum)return nullptr;
    auto p=&bytes[index(k)];
    return p->second==absent ? nullptr : p;
  }
  bool count(Key k) const {return find(k)!=nullptr;}
  struct Each {
    const NodeBytes* map;
    unsigned i;
    auto operator*()const{
      auto k=map->occupied[i];
      return std::make_pair(k,map->bytes[index(k)].second);
    }
    void operator++(){++i;}
    bool operator!=(std::nullptr_t)const{return i<map->size();}
  };
  Each begin()const{return {this,0};}
  std::nullptr_t end()const{return nullptr;}
  void swap(NodeBytes& other){
    occupied.swap(other.occupied);
    bytes.swap(other.bytes);
  }
  bool operator==(const NodeBytes& other)const{
    if(size()!=other.size())return false;
    for(Key k:occupied){
      unsigned i=index(k);
      if(bytes[i].second!=other.bytes[i].second)return false;
    }
    return true;
  }
  bool operator!=(const NodeBytes& other)const{return !(*this==other);}
};
