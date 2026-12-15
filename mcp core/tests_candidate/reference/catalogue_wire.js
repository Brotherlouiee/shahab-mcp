// Synthetic R16 values. Generate with Node's WHATWG URLSearchParams.
// No input from the Core, its profile builder, or a live session.
const body = new URLSearchParams()
for (const [suffix, column, operator, type, value, label] of [
  ['code2','code','LIKE','TEXT',''],
  ['title3','title','LIKE','TEXT',''],
  ['category2','web_directories','WD_LIKE','NUMERIC','100930'],
  ['province2','province','0|=','TEXT','8','تهران'],
  ['city3','city','0|=','TEXT','1110','تهران'],
  ['postal_code4','postal_code','LIKE','TEXT',''],
  ['status4','status','0|=','TEXT','ALL',''],
  ['address2','address','LIKE','TEXT',''],
  ['facilities0','facilities','MULTISELECT','NUMERIC','set','']
]) {
  const put = (key, v) => body.append(key+'[agn_'+suffix+']', v)
  put('sisSearchoperators',operator)
  put('sisSearchColumns', suffix==='category2' ? column : 'agn_'+column)
  put('sisSearchColTypes',type)
  put('sisSearchParams',value)
  if (suffix==='category2') continue
  if (suffix==='facilities0') {
    put('sisSearchOperation','LIKE')
    body.append('agn_facilities0[ALL]','')
  }
  if (label!==undefined) put('sisControlText',label)
  put('sisDescription',suffix==='status4'?'  col-12 col-sm-12 col-md-12 col-lg-12 col-xl-12':'')
}
body.append('formCSRFToken[content_search_form_210660]','')
body.append('formGenerateTime','F'.repeat(10))
body.append('activeFormName','A'.repeat(26))
body.append('secToken','T'.repeat(128))
body.append('32e883e0a7ffb7ac02c7d5071f345a4a_validations','V'.repeat(296))
body.append('SearchBtn','FST01')
body.append('SearchBtn','SND02')
process.stdout.write(body.toString())
