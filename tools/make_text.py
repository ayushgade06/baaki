"""Interface text in three languages -> static/text.json. Fixed strings, never machine-translated at runtime.
Hindi and Marathi were drafted with an AI assistant and still need a fluent speaker's check (see README)."""
import json, pathlib
T = """
tagline|Your payslip, checked against the law|आपकी वेतन पर्ची, कानून से मिलाकर देखी गई|तुमची वेतन पावती, कायद्याशी ताडून पाहिलेली
intro|Photograph a wage slip. Baaki compares it with the government's minimum wage order and shows the line that proves it.|वेतन पर्ची की फ़ोटो लें। बाकी उसे सरकार के न्यूनतम वेतन आदेश से मिलाता है और वह पंक्ति दिखाता है जो इसे साबित करती है।|वेतन पावतीचा फोटो घ्या. बाकी ती सरकारच्या किमान वेतन आदेशाशी ताडून पाहते आणि पुरावा देणारी ओळ दाखवते.
nav_check|Check|जाँचें|तपासा
nav_break|Break a digit|एक अंक बिगाड़ें|एक अंक बिघडवा
nav_order|Read an order|आदेश पढ़ें|आदेश वाचा
nav_measured|Accuracy|सटीकता|अचूकता
lang|Language|भाषा|भाषा
start|Check my payslip|मेरी पर्ची जाँचें|माझी पावती तपासा
start_sample|Try a sample slip|नमूना पर्ची आज़माएँ|नमुना पावती वापरून पाहा
privacy|Your slip is never saved. It is read in memory and gone within 15 minutes.|आपकी पर्ची कभी सहेजी नहीं जाती। वह केवल मेमोरी में पढ़ी जाती है और 15 मिनट में मिट जाती है।|तुमची पावती कधीच साठवली जात नाही. ती फक्त मेमरीमध्ये वाचली जाते आणि १५ मिनिटांत पुसली जाते.
samples_note|Made-up slips. Patram read these earlier, so they open at once.|बनाई हुई पर्चियाँ। पत्रम इन्हें पहले पढ़ चुका है, इसलिए ये तुरंत खुलती हैं।|तयार केलेल्या पावत्या. पत्रमने त्या आधीच वाचल्या आहेत, म्हणून त्या लगेच उघडतात.
synthetic|Synthetic sample, not a real person's slip|बनाया हुआ नमूना, किसी असली व्यक्ति की पर्ची नहीं|तयार केलेला नमुना, खऱ्या व्यक्तीची पावती नाही
photo_h|Photograph the slip|पर्ची की फ़ोटो लें|पावतीचा फोटो घ्या
photo_p|Lay it flat in good light and fill the frame. You can cover the name and bank number.|उसे अच्छी रोशनी में सीधा रखें और पूरा फ़्रेम भरें। नाम और बैंक नंबर ढक सकते हैं।|ती चांगल्या प्रकाशात सपाट ठेवा आणि पूर्ण चौकट भरा. नाव आणि बँक क्रमांक झाकू शकता.
choose|Take or choose a photo|फ़ोटो लें या चुनें|फोटो घ्या किंवा निवडा
drop|or drop a JPG, PNG or PDF here|या JPG, PNG या PDF यहाँ छोड़ें|किंवा JPG, PNG किंवा PDF येथे टाका
type_in|Type the values in instead|इसके बजाय मान खुद लिखें|त्याऐवजी आकडे स्वतः लिहा
samples_h|No slip with you? Use a sample|पर्ची साथ नहीं है? नमूना लें|पावती जवळ नाही? नमुना वापरा
sample_short|Security guard, October 2026|सुरक्षा गार्ड, अक्टूबर 2026|सुरक्षा रक्षक, ऑक्टोबर 2026
sample_24|Form V slip, November 2026|फ़ॉर्म V पर्ची, नवंबर 2026|फॉर्म V पावती, नोव्हेंबर 2026
sample_26|Housekeeping, May 2026|हाउसकीपिंग, मई 2026|हाउसकीपिंग, मे 2026
offline|New photos cannot be read at the moment, because the reader needs a graphics card that is switched off. Samples and typed values work.|नई फ़ोटो अभी नहीं पढ़ी जा सकती, क्योंकि रीडर का ग्राफ़िक्स कार्ड बंद है। नमूने और लिखे हुए मान काम करते हैं।|नवीन फोटो सध्या वाचता येत नाहीत, कारण रीडरचे ग्राफिक्स कार्ड बंद आहे. नमुने आणि लिहिलेले आकडे चालतात.
reading|Reading your slip|आपकी पर्ची पढ़ी जा रही है|तुमची पावती वाचत आहे
checking|Checking the sums|जोड़ जाँचा जा रहा है|बेरीज तपासत आहे
waking|Waking the reader. The first check after a quiet spell takes a few minutes.|रीडर शुरू हो रहा है। काफ़ी देर बाद की पहली जाँच में कुछ मिनट लगते हैं।|रीडर सुरू होत आहे. बऱ्याच वेळानंतरच्या पहिल्या तपासणीला काही मिनिटे लागतात.
confirm_h|Is this what the slip says?|क्या पर्ची में यही लिखा है?|पावतीत हेच लिहिले आहे का?
confirm_p|Compare with the paper and correct anything that is wrong.|कागज़ से मिलाएँ और जो गलत हो उसे ठीक करें।|कागदाशी ताडून पाहा आणि चूक असेल ते दुरुस्त करा.
typed_h|What does the slip say?|पर्ची में क्या लिखा है?|पावतीत काय लिहिले आहे?
doubt|We could not read this. What does it say?|हम इसे नहीं पढ़ सके। इसमें क्या लिखा है?|आम्हाला हे वाचता आले नाही. काय लिहिले आहे?
doubt_guess|Our two readings did not settle on this. One of them says {x}.|हमारी दो बार की पढ़ाई इस पर सहमत नहीं हुई। एक में {x} है।|आमच्या दोन वाचनांचे यावर एकमत झाले नाही. एकात {x} आहे.
sums_ok|The slip's own sums add up.|पर्ची का अपना जोड़ सही है।|पावतीची स्वतःची बेरीज बरोबर आहे.
sums_bad|The slip's own sums do not add up as read, so please check the amounts.|पढ़े गए मानों से पर्ची का जोड़ नहीं मिलता, इसलिए रकम जाँच लें।|वाचलेल्या आकड्यांनुसार पावतीची बेरीज जुळत नाही, म्हणून रकमा तपासा.
f_period|Month|महीना|महिना
f_paid_days|Paid days|भुगतान दिवस|पगारी दिवस
f_basic|Basic wage|मूल वेतन|मूळ वेतन
f_da|Dearness allowance (DA)|महंगाई भत्ता (DA)|महागाई भत्ता (DA)
f_retaining_allowance|Retaining allowance|रिटेनिंग भत्ता|रिटेनिंग भत्ता
f_other_earnings|Other allowances, such as HRA|अन्य भत्ते, जैसे HRA|इतर भत्ते, जसे HRA
f_overtime_hours|Overtime hours|ओवरटाइम घंटे|जादा कामाचे तास
f_overtime_pay|Overtime pay|ओवरटाइम वेतन|जादा कामाचे वेतन
f_total_deductions|Total deductions|कुल कटौती|एकूण कपात
bad_number|Enter a number between {a} and {b}.|{a} और {b} के बीच की संख्या लिखें।|{a} ते {b} मधील संख्या लिहा.
fill_doubt|Type what the slip says here. If it is not on the slip, enter 0.|पर्ची में जो लिखा है वह यहाँ लिखें। पर्ची में न हो तो 0 लिखें।|पावतीत जे आहे ते येथे लिहा. पावतीत नसेल तर 0 लिहा.
need_month|Choose the month on the slip.|पर्ची का महीना चुनें।|पावतीवरील महिना निवडा.
next|Continue|आगे बढ़ें|पुढे
back|Back|पीछे|मागे
q_h|Which rate applies to you?|आप पर कौन सी दर लागू है?|तुम्हाला कोणता दर लागू आहे?
q_p|The law sets different rates by workplace, job, skill and place. We never guess these.|कानून कार्यस्थल, काम, कौशल और जगह के हिसाब से अलग दरें तय करता है। हम इनका अनुमान नहीं लगाते।|कायदा कामाचे ठिकाण, काम, कौशल्य आणि जागेनुसार वेगळे दर ठरवतो. आम्ही त्याचा अंदाज लावत नाही.
q_sphere|Whose site do you work at?|आपका कार्यस्थल किसका है?|तुमचे कामाचे ठिकाण कोणाचे आहे?
s_central|Central government site|केंद्र सरकार का कार्यस्थल|केंद्र सरकारचे ठिकाण
s_central_p|Railway, bank, port, airport, mine, or a central office or company, including through a contractor|रेलवे, बैंक, बंदरगाह, हवाई अड्डा, खदान, या केंद्रीय कार्यालय या कंपनी, ठेकेदार के ज़रिए भी|रेल्वे, बँक, बंदर, विमानतळ, खाण, किंवा केंद्रीय कार्यालय वा कंपनी, कंत्राटदारामार्फतही
s_state|Private or state workplace|निजी या राज्य सरकार का कार्यस्थल|खासगी किंवा राज्य सरकारचे ठिकाण
s_state_p|Shops, factories, housing societies, offices, state departments|दुकान, कारखाना, हाउसिंग सोसाइटी, दफ़्तर, राज्य विभाग|दुकान, कारखाना, गृहनिर्माण संस्था, कार्यालय, राज्य विभाग
s_unknown|I am not sure|मुझे पक्का नहीं पता|मला खात्री नाही
q_work|What work do you do?|आप क्या काम करते हैं?|तुम्ही कोणते काम करता?
q_skill|What is your skill level?|आपका कौशल स्तर क्या है?|तुमची कौशल्य पातळी कोणती?
q_city|Where is the workplace?|कार्यस्थल कहाँ है?|कामाचे ठिकाण कुठे आहे?
q_city_other|Any other place|कोई और जगह|इतर कोणतेही ठिकाण
q_ground|Do you work above or below ground?|आप ज़मीन के ऊपर काम करते हैं या नीचे?|तुम्ही जमिनीवर काम करता की जमिनीखाली?
above|Above ground|ज़मीन के ऊपर|जमिनीवर
below|Below ground|ज़मीन के नीचे|जमिनीखाली
w_agriculture|Farm work|खेती का काम|शेतीकाम
w_mines|Mine work|खदान का काम|खाणकाम
w_construction|Construction, roads, cables, pipelines|निर्माण, सड़क, केबल, पाइपलाइन|बांधकाम, रस्ते, केबल, पाइपलाइन
w_sweeping|Sweeping and cleaning|झाड़ू और सफ़ाई|झाडू आणि सफाई
w_loading|Loading and unloading|माल चढ़ाना और उतारना|माल चढवणे व उतरवणे
w_watch_unarmed|Security guard, without a weapon|सुरक्षा गार्ड, बिना हथियार|सुरक्षा रक्षक, शस्त्राशिवाय
w_watch_armed|Security guard, with a weapon|सुरक्षा गार्ड, हथियार के साथ|सुरक्षा रक्षक, शस्त्रासह
w_stone_mines|Stone breaking, paid by the piece|पत्थर तोड़ना, काम के हिसाब से|दगड फोडणे, नगावर मजुरी
w_none|None of these|इनमें से कोई नहीं|यापैकी काहीही नाही
c_unskilled|Unskilled|अकुशल|अकुशल
c_semi_skilled|Semi-skilled, or supervising unskilled work|अर्ध-कुशल, या अकुशल काम की देखरेख|अर्धकुशल, किंवा अकुशल कामावर देखरेख
c_skilled|Skilled or clerical|कुशल या लिपिकीय|कुशल किंवा लिपिक
c_highly_skilled|Highly skilled|अति कुशल|अतिकुशल
c_none|I do not know|मुझे नहीं पता|मला माहीत नाही
c_any|All levels|सभी स्तर|सर्व पातळ्या
see|See the result|नतीजा देखें|निकाल पाहा
v_short|At least {x} appears short for {m}.|{m} में कम से कम {x} का भुगतान कम दिखता है।|{m} साठी किमान {x} कमी दिल्याचे दिसते.
v_ok|This slip is not below the minimum wage for {m}.|{m} के लिए यह पर्ची न्यूनतम वेतन से कम नहीं है।|{m} साठी ही पावती किमान वेतनापेक्षा कमी नाही.
v_unknown|We cannot tell from this slip.|इस पर्ची से हम नहीं बता सकते।|या पावतीवरून सांगता येत नाही.
stamp_ok|ठीक|ठीक|ठीक
due|Legal minimum|कानूनी न्यूनतम वेतन|कायदेशीर किमान वेतन
paid|Wages on the slip|पर्ची पर वेतन|पावतीवरील वेतन
balance|Still owed, at least|बाकी, कम से कम|बाकी, किमान
days_x|{d} days at {r}|{d} दिन, {r} प्रतिदिन|{d} दिवस, {r} प्रतिदिन
basic_da|Basic and dearness allowance|मूल वेतन और महंगाई भत्ता|मूळ वेतन आणि महागाई भत्ता
working|Every step of the sum|हिसाब का हर कदम|हिशोबाची प्रत्येक पायरी
show_law|Show me the law|मुझे कानून दिखाएँ|मला कायदा दाखवा
write_letter|Write the letter|पत्र लिखें|पत्र लिहा
again|Check another slip|दूसरी पर्ची जाँचें|दुसरी पावती तपासा
change|Change an answer|जवाब बदलें|उत्तर बदला
fl_EXCLUSIONS_ADDED_BACK|Allowances are more than half of the pay, so the law counts the extra part as wages.|भत्ते वेतन के आधे से ज़्यादा हैं, इसलिए कानून अतिरिक्त हिस्से को वेतन मानता है।|भत्ते वेतनाच्या निम्म्याहून जास्त आहेत, म्हणून कायदा जादा भाग वेतन मानतो.
fl_ALLOWANCES_MAY_COUNT|The slip also pays other allowances that are larger than this gap. Your employer may argue that some of them count as wages, so ask for the working before you claim.|पर्ची में दूसरे भत्ते इस कमी से ज़्यादा हैं। नियोक्ता कह सकता है कि उनमें से कुछ वेतन में गिने जाते हैं, इसलिए दावा करने से पहले हिसाब माँगें।|पावतीत इतर भत्ते या कमतरतेपेक्षा जास्त आहेत. त्यातील काही वेतनात मोजले जातात असे मालक म्हणू शकतो, म्हणून दावा करण्यापूर्वी हिशोब मागा.
fl_DEDUCTIONS_OVER_HALF|Deductions are more than half of the wages. The law caps them at half.|कटौती वेतन के आधे से ज़्यादा है। कानून के अनुसार वह आधे से ज़्यादा नहीं हो सकती।|कपात वेतनाच्या निम्म्याहून जास्त आहे. कायद्यानुसार ती निम्म्याहून जास्त असू शकत नाही.
r_SPHERE_UNKNOWN|We do not know whose site you work at. Central and state rates differ, so ask your contractor which government's order they follow.|हमें नहीं पता कि आपका कार्यस्थल किसका है। केंद्र और राज्य की दरें अलग हैं, इसलिए ठेकेदार से पूछें कि वे किस सरकार का आदेश मानते हैं।|तुमचे कामाचे ठिकाण कोणाचे आहे हे माहीत नाही. केंद्र आणि राज्याचे दर वेगळे आहेत, म्हणून कंत्राटदाराला विचारा की ते कोणत्या सरकारचा आदेश पाळतात.
r_STATE_NOT_LOADED|Your state's own order applies to you, and Baaki does not have a current one yet. Your state labour department publishes it.|आप पर आपके राज्य का आदेश लागू है, और बाकी के पास अभी उसका ताज़ा आदेश नहीं है। राज्य का श्रम विभाग उसे प्रकाशित करता है।|तुम्हाला तुमच्या राज्याचा आदेश लागू आहे आणि बाकीकडे सध्याचा आदेश अजून नाही. राज्याचा कामगार विभाग तो प्रसिद्ध करतो.
r_NO_ORDER_FOR_PERIOD|We have no wage order for that month. Orders loaded cover October 2025 onwards.|उस महीने का वेतन आदेश हमारे पास नहीं है। हमारे आदेश अक्टूबर 2025 से शुरू होते हैं।|त्या महिन्याचा वेतन आदेश आमच्याकडे नाही. आमचे आदेश ऑक्टोबर 2025 पासून आहेत.
r_CATEGORY_UNKNOWN|The order has no single rate for these answers. Your job title or appointment letter may give your skill level.|इन जवाबों के लिए आदेश में कोई एक दर नहीं है। आपके पदनाम या नियुक्ति पत्र में कौशल स्तर हो सकता है।|या उत्तरांसाठी आदेशात एकच दर नाही. तुमच्या पदनामात किंवा नियुक्तीपत्रात कौशल्य पातळी असू शकते.
r_NO_MATCHING_RATE|The order has no rate for these answers.|इन जवाबों के लिए आदेश में दर नहीं है।|या उत्तरांसाठी आदेशात दर नाही.
r_RATE_UNREADABLE|The order prints this rate, but we could not prove our reading of it, so we will not use it. Open the order and read the line yourself.|आदेश में यह दर छपी है, पर हम अपनी पढ़ाई साबित नहीं कर सके, इसलिए उसका उपयोग नहीं करेंगे। आदेश खोलकर वह पंक्ति खुद पढ़ें।|आदेशात हा दर छापला आहे, पण आमचे वाचन सिद्ध झाले नाही, म्हणून तो वापरणार नाही. आदेश उघडून ती ओळ स्वतः वाचा.
r_PIECE_RATE|This work is paid by the piece, not by the day. A slip with days alone cannot settle it.|इस काम का भुगतान दिन के हिसाब से नहीं, काम की मात्रा से होता है। केवल दिनों वाली पर्ची से यह तय नहीं हो सकता।|या कामाची मजुरी दिवसावर नाही, नगावर दिली जाते. फक्त दिवस असलेल्या पावतीवरून हे ठरवता येत नाही.
r_PAID_DAYS_MISSING|The number of paid days is missing. Your attendance record would settle it.|भुगतान दिवसों की संख्या नहीं है। आपकी हाज़िरी से यह तय हो सकता है।|पगारी दिवसांची संख्या नाही. तुमच्या हजेरीवरून हे ठरू शकते.
r_BASIC_MISSING|The basic wage is missing. Ask for a slip that shows it.|मूल वेतन नहीं है। ऐसी पर्ची माँगें जिसमें वह हो।|मूळ वेतन नाही. ते दाखवणारी पावती मागा.
law_h|This is the line in the order|आदेश में यह पंक्ति है|आदेशातील ती ओळ ही आहे
law_page|Page {p} of {o}, in force from {d}|{o} का पृष्ठ {p}, {d} से लागू|{o} चे पृष्ठ {p}, {d} पासून लागू
law_open|Open the source PDF|मूल PDF खोलें|मूळ PDF उघडा
law_alt|The wage table from the order. The marked cell reads {s}.|आदेश की वेतन तालिका। चिह्नित खाने में {s} लिखा है।|आदेशातील वेतन तक्ता. खूण केलेल्या चौकटीत {s} आहे.
p_basic|Basic|मूल|मूळ
p_allowance|Allowance|भत्ता|भत्ता
p_total|A day's wage|एक दिन का वेतन|एका दिवसाचे वेतन
why_h|Why we trust this number|हम इस संख्या पर भरोसा क्यों करते हैं|या आकड्यावर विश्वास का ठेवतो
e_C1|The printed sum adds up.|छपा हुआ जोड़ सही है।|छापलेली बेरीज बरोबर आहे.
e_C2|The allowance matches the order's separate allowance table.|भत्ता आदेश की अलग भत्ता तालिका से मेल खाता है।|भत्ता आदेशातील वेगळ्या भत्ता तक्त्याशी जुळतो.
e_C3|The allowance is the same across this industry's rows.|इस उद्योग की सभी पंक्तियों में भत्ता समान है।|या उद्योगाच्या सर्व ओळींत भत्ता समान आहे.
e_C4|The same rate is printed again elsewhere in the order.|यही दर आदेश में दूसरी जगह फिर छपी है।|हाच दर आदेशात दुसऱ्या ठिकाणी पुन्हा छापला आहे.
repaired|Patram first read {a}. The rest of the order showed one correction, and a second look at the row confirmed it.|पत्रम ने पहले {a} पढ़ा। आदेश के दूसरे हिस्सों से एक ही सुधार निकला, और पंक्ति को दोबारा देखने पर वह पक्का हुआ।|पत्रमने आधी {a} वाचले. उर्वरित आदेशातून एकच दुरुस्ती निघाली, आणि ओळ पुन्हा पाहिल्यावर ती पक्की झाली.
next_h|What you can do|आप क्या कर सकते हैं|तुम्ही काय करू शकता
n1|Show the letter to your employer or contractor and ask for the balance.|पत्र अपने नियोक्ता या ठेकेदार को दिखाएँ और बाकी रकम माँगें।|पत्र मालकाला किंवा कंत्राटदाराला दाखवा आणि बाकी रक्कम मागा.
n2|If it is not paid, a claim can be filed by you, a registered trade union you belong to, or an Inspector-cum-Facilitator.|न मिलने पर आप, आपकी पंजीकृत यूनियन, या निरीक्षक-सह-सुविधाकर्ता दावा कर सकते हैं।|न मिळाल्यास तुम्ही, तुमची नोंदणीकृत संघटना, किंवा निरीक्षक-तथा-सुविधाकर्ता दावा करू शकता.
n3|Claims must be made within three years. Keep every slip and attendance record.|दावा तीन साल के भीतर करना होता है। हर पर्ची और हाज़िरी सँभालकर रखें।|दावा तीन वर्षांच्या आत करावा लागतो. प्रत्येक पावती आणि हजेरी जपून ठेवा.
not_advice|This is a reading of public documents, not legal advice. The authority decides the final amount.|यह सार्वजनिक दस्तावेज़ों का पाठ है, कानूनी सलाह नहीं। अंतिम रकम प्राधिकारी तय करता है।|हे सार्वजनिक कागदपत्रांचे वाचन आहे, कायदेशीर सल्ला नाही. अंतिम रक्कम प्राधिकारी ठरवतो.
letter_h|A letter you can hand over|एक पत्र जो आप दे सकते हैं|तुम्ही देऊ शकता असे पत्र
letter_p|Fill in the names by hand after printing. Baaki sends nothing for you.|छापने के बाद नाम हाथ से भरें। बाकी आपकी ओर से कुछ नहीं भेजता।|छापल्यानंतर नावे हाताने भरा. बाकी तुमच्या वतीने काहीही पाठवत नाही.
print|Print the letter|पत्र छापें|पत्र छापा
l_to|To: ____________________ (employer or contractor)|सेवा में: ____________________ (नियोक्ता या ठेकेदार)|प्रति: ____________________ (मालक किंवा कंत्राटदार)
l_from|From: ____________________|प्रेषक: ____________________|प्रेषक: ____________________
l_date|Date: ____________|दिनांक: ____________|दिनांक: ____________
l_subject|Subject: wages below the notified minimum for {m}|विषय: {m} के लिए अधिसूचित न्यूनतम से कम वेतन|विषय: {m} साठी अधिसूचित किमान वेतनापेक्षा कमी वेतन
l_body|My wage slip for {m} shows {d} paid days and {p} as wages. The minimum wage order {n} ({o}), in force from {e}, fixes {b} + {a} = {t} a day for this work, printed on page {g}. For {d} days that comes to {u}.|{m} की मेरी वेतन पर्ची में {d} भुगतान दिवस और {p} वेतन लिखा है। {e} से लागू न्यूनतम वेतन आदेश {n} ({o}) इस काम के लिए {b} + {a} = {t} प्रतिदिन तय करता है, जो पृष्ठ {g} पर छपा है। {d} दिनों के लिए यह {u} होता है।|{m} च्या माझ्या वेतन पावतीत {d} पगारी दिवस आणि {p} वेतन लिहिले आहे. {e} पासून लागू किमान वेतन आदेश {n} ({o}) या कामासाठी {b} + {a} = {t} प्रतिदिन ठरवतो, जो पृष्ठ {g} वर छापला आहे. {d} दिवसांसाठी ते {u} होते.
l_ask|At least {s} therefore appears to be short. Please check this and pay the balance, or tell me in writing how the wage was worked out.|इसलिए कम से कम {s} का भुगतान कम दिखता है। कृपया जाँच करके बाकी रकम दें, या लिखित में बताएँ कि वेतन कैसे निकाला गया।|म्हणून किमान {s} कमी दिल्याचे दिसते. कृपया तपासून बाकी रक्कम द्या, किंवा वेतन कसे काढले ते लेखी कळवा.
l_law|Section 5 of the Code on Wages, 2019 does not allow wages below the notified minimum.|मजदूरी संहिता, 2019 की धारा 5 अधिसूचित न्यूनतम से कम वेतन की अनुमति नहीं देती।|वेतन संहिता, 2019 चे कलम 5 अधिसूचित किमान वेतनापेक्षा कमी वेतनाला परवानगी देत नाही.
l_sign|Signature: ____________________|हस्ताक्षर: ____________________|स्वाक्षरी: ____________________
b_h|Make the reader wrong. Watch the order correct it.|रीडर से गलती करवाएँ। देखें, आदेश उसे सुधारता है।|रीडरकडून चूक करवा. आदेश ती कशी सुधारतो ते पाहा.
b_p|Every rate is printed as a sum. Change any digit below, as if it had been misread. The same code that checks real readings decides what to do.|हर दर एक जोड़ के रूप में छपी है। नीचे कोई भी अंक बदलें, मानो वह गलत पढ़ा गया हो। असली पढ़ाई जाँचने वाला वही कोड फ़ैसला करता है।|प्रत्येक दर बेरजेच्या रूपात छापला आहे. खाली कोणताही अंक बदला, जणू तो चुकीचा वाचला गेला. खऱ्या वाचनाची तपासणी करणारा तोच कोड निर्णय घेतो.
b_rate|Rate|दर|दर
b_tap|Press a digit to change it|अंक बदलने के लिए उसे दबाएँ|अंक बदलण्यासाठी तो दाबा
b_use|Let the decoder look at the rest of the order|डिकोडर को आदेश के दूसरे हिस्से देखने दें|डिकोडरला उर्वरित आदेश पाहू द्या
b_reset|Put the digits back|अंक वापस रखें|अंक पूर्ववत करा
b_fine|The sum adds up, so the rate is used as read.|जोड़ सही है, इसलिए दर जैसी पढ़ी गई वैसी ही ली जाती है।|बेरीज बरोबर आहे, म्हणून दर वाचला तसाच वापरला जातो.
b_lucky|The sum still adds up, so arithmetic alone cannot see this misreading. In a real order the separate allowance table and the second printing are the remaining checks.|जोड़ अब भी सही है, इसलिए केवल गणित से यह गलती नहीं दिखती। असली आदेश में अलग भत्ता तालिका और दूसरी छपाई से जाँच होती है।|बेरीज अजूनही बरोबर आहे, म्हणून केवळ गणिताने ही चूक दिसत नाही. खऱ्या आदेशात वेगळा भत्ता तक्ता आणि दुसरी छपाई या उरलेल्या तपासण्या आहेत.
b_options|The sum is broken. Changing digits could fix it in {n} ways, so the sum alone proves nothing.|जोड़ टूट गया। अंक बदलकर इसे {n} तरीकों से ठीक किया जा सकता है, इसलिए केवल जोड़ से कुछ साबित नहीं होता।|बेरीज तुटली. अंक बदलून ती {n} प्रकारे दुरुस्त होऊ शकते, म्हणून केवळ बेरजेने काहीच सिद्ध होत नाही.
b_repaired|Repaired: only {v} is printed elsewhere in this order, and it matches the recorded reading of the row.|सुधारा गया: इस आदेश में दूसरी जगह केवल {v} छपा है, और वह पंक्ति की दर्ज पढ़ाई से मेल खाता है।|दुरुस्त केले: या आदेशात इतरत्र फक्त {v} छापले आहे, आणि ते ओळीच्या नोंदलेल्या वाचनाशी जुळते.
b_refused|Refused: nothing else in the order settles which digit is wrong, so this rate would not be used.|अस्वीकार: आदेश में और कुछ नहीं बताता कि कौन सा अंक गलत है, इसलिए यह दर नहीं ली जाएगी।|नाकारले: कोणता अंक चुकीचा आहे हे आदेशात इतर काहीही ठरवत नाही, म्हणून हा दर वापरला जाणार नाही.
b_more|and {n} more|और {n}|आणि आणखी {n}
b_where|Also printed for|इनके लिए भी छपा है|यासाठीही छापले आहे
o_h|Read an order page|आदेश का पृष्ठ पढ़ें|आदेशाचे पान वाचा
o_p|Upload one page of any wage order that prints basic + allowance = total. Every sum comes back proven, repaired or refused.|किसी भी वेतन आदेश का एक पृष्ठ डालें जिसमें मूल + भत्ता = कुल छपा हो। हर जोड़ के साथ बताया जाता है कि वह साबित हुआ, सुधारा गया या अस्वीकृत हुआ।|मूळ + भत्ता = एकूण छापलेल्या कोणत्याही वेतन आदेशाचे एक पान टाका. प्रत्येक बेरीज सिद्ध झाली, दुरुस्त केली की नाकारली हे सांगितले जाते.
o_none|No printed sums were found on this page.|इस पृष्ठ पर कोई छपा जोड़ नहीं मिला।|या पानावर छापलेली बेरीज सापडली नाही.
o_row|Row|पंक्ति|ओळ
o_read|Read as|पढ़ा गया|वाचले
o_status|Status|स्थिति|स्थिती
st_PROVEN|Proven|साबित|सिद्ध
st_REPAIRED|Repaired|सुधारा गया|दुरुस्त
st_UNREADABLE|Refused|अस्वीकृत|नाकारले
m_h|How we measured it|हमने कैसे मापा|आम्ही कसे मोजले
m_none|The evaluation has not been run yet, so there are no numbers to show.|मूल्यांकन अभी नहीं चलाया गया है, इसलिए दिखाने को कोई संख्या नहीं है।|मूल्यमापन अजून चालवलेले नाही, म्हणून दाखवण्यासाठी आकडे नाहीत.
err_h|That did not work|यह नहीं हो पाया|हे झाले नाही
err_net|Could not reach Baaki. Check your connection and try again.|बाकी तक नहीं पहुँच सके। कनेक्शन जाँचें और फिर कोशिश करें।|बाकीपर्यंत पोहोचता आले नाही. जोडणी तपासा आणि पुन्हा प्रयत्न करा.
x_NO_JOB|That check has expired. Start again.|इस जाँच का समय पूरा हो गया। फिर से शुरू करें।|या तपासणीची वेळ संपली. पुन्हा सुरू करा.
x_TOO_LARGE|The file is larger than 10 MB. Try a photo instead of a scan.|फ़ाइल 10 MB से बड़ी है। स्कैन के बजाय फ़ोटो लें।|फाइल 10 MB पेक्षा मोठी आहे. स्कॅनऐवजी फोटो घ्या.
x_TOO_MANY_PAGES|Send a PDF of at most 3 pages.|अधिकतम 3 पन्नों का PDF भेजें।|जास्तीत जास्त 3 पानांचा PDF पाठवा.
x_WRONG_TYPE|This file could not be opened. Send a photo (JPG or PNG) or a PDF.|यह फ़ाइल नहीं खुली। फ़ोटो (JPG या PNG) या PDF भेजें।|ही फाइल उघडली नाही. फोटो (JPG किंवा PNG) किंवा PDF पाठवा.
x_NOT_A_PAYSLIP|This does not look like a wage slip.|यह वेतन पर्ची नहीं लगती।|ही वेतन पावती वाटत नाही.
x_RATE_LIMIT|That is the limit for one hour. You can still type the values in yourself.|एक घंटे की सीमा पूरी हो गई। आप मान खुद लिख सकते हैं।|एका तासाची मर्यादा संपली. तुम्ही आकडे स्वतः लिहू शकता.
x_NO_ORDERS|No wage order has been read yet, so there is nothing to compare with.|अभी कोई वेतन आदेश नहीं पढ़ा गया है, इसलिए तुलना के लिए कुछ नहीं है।|अजून कोणताही वेतन आदेश वाचलेला नाही, म्हणून तुलना करण्यासाठी काही नाही.
x_READER_UNAVAILABLE|The reader is not running right now. You can type the values in yourself.|रीडर अभी नहीं चल रहा है। आप मान खुद लिख सकते हैं।|रीडर सध्या चालू नाही. तुम्ही आकडे स्वतः लिहू शकता.
x_READ_FAILED|Something went wrong while reading. Try again, or type the values in.|पढ़ते समय गड़बड़ हुई। फिर कोशिश करें, या मान लिखें।|वाचताना अडचण आली. पुन्हा प्रयत्न करा, किंवा आकडे लिहा.
x_TOO_BLURRED|The photo is blurred. Hold still, tap to focus and try again.|फ़ोटो धुंधली है। हाथ स्थिर रखें, फ़ोकस के लिए दबाएँ और फिर कोशिश करें।|फोटो अस्पष्ट आहे. हात स्थिर ठेवा, फोकससाठी दाबा आणि पुन्हा प्रयत्न करा.
x_TOO_DARK|The photo is too dark. Move to better light.|फ़ोटो में अँधेरा है। बेहतर रोशनी में जाएँ।|फोटोत खूप अंधार आहे. चांगल्या प्रकाशात जा.
x_TOO_SMALL|The photo is too small to read. Move closer.|फ़ोटो पढ़ने के लिए बहुत छोटी है। पास जाएँ।|फोटो वाचण्यासाठी खूप लहान आहे. जवळ जा.
retry|Try another photo|दूसरी फ़ोटो लें|दुसरा फोटो घ्या
choose_one|Choose an answer for each question.|हर सवाल का जवाब चुनें।|प्रत्येक प्रश्नाचे उत्तर निवडा.
skip|Skip to content|सीधे सामग्री पर जाएँ|थेट मजकुराकडे जा
"""
out = {"en": {}, "hi": {}, "mr": {}}
for ln in T.strip().splitlines():
    k, *v = ln.split("|")
    assert len(v) == 3, ln
    for lang, s in zip(out, v):
        out[lang][k] = s
import re
for k, s in out["en"].items():
    assert all(set(re.findall(r"\{\w\}", s)) == set(re.findall(r"\{\w\}", out[x][k])) for x in out), k
p = pathlib.Path(__file__).parents[1] / "baaki/static/text.json"
p.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(out["en"]), "strings x 3")
