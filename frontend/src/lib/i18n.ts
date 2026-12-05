export type Lang = "en" | "hi" | "mr";

export interface UiDict {
  appTitle: string;
  appSubtitle: string;
  voiceOn: string;
  muted: string;
  mobileView: string;
  desktopView: string;
  connectedSystems: string;
  activeSwarm: string;
  quickPromptsTitle: string;
  readyTitle: string;
  readyDesc: string;
  officerLabel: string;
  replayVoice: string;
  remediationTitle: string;
  agentTraceTitle: string;
  inputPlaceholder: string;
  listeningPlaceholder: string;
  askBtn: string;
  thinkingBtn: string;
  citationsTitle: string;
  citationsEmpty: string;
  approvalTitle: string;
  approvalEmpty: string;
  requestedBy: string;
  approveBtn: string;
  cancelBtn: string;
  ticketsTitle: string;
  auditTrailTitle: string;
  auditTrailEmpty: string;
  zeroMasterNote: string;
  mobileTitle: string;
  mobilePromptHint: string;
  mobileSpeak: string;
  mobileStop: string;
  voiceSummary: string;
  startLiveBtn: string;
  stopLiveBtn: string;
  interruptBtn: string;
  systemPromptBtn: string;
  capturedKbTitle: string;
  capturedKbEmpty: string;
  quickPrompts: string[];
}

export const I18N: Record<Lang, UiDict> = {
  en: {
    appTitle: "MyVoice MyCyberSecurity — Officer Voice Console",
    appSubtitle: "Your Voice. Your Cybersecurity. Your Control. · Powered by Google Gemini & 5 MCP Microservices",
    voiceOn: "Voice On",
    muted: "Muted",
    mobileView: "Mobile View",
    desktopView: "Desktop View",
    connectedSystems: "Connected Systems (5 MCP)",
    activeSwarm: "Active 6-Agent Swarm",
    quickPromptsTitle: "1-Click Officer Voice Prompts",
    readyTitle: "Ready for Your Voice Command",
    readyDesc: "Click the microphone below or pick any prompt above to ask natural questions across all 5 connected government security systems.",
    officerLabel: "Officer",
    replayVoice: "Replay Voice",
    remediationTitle: "Guided Remediation Steps:",
    agentTraceTitle: "Live Multi-Agent Execution Trace:",
    inputPlaceholder: "Speak or type any security, audit, policy, SIEM, or ticket question…",
    listeningPlaceholder: "Listening… speak your security question now",
    askBtn: "Ask",
    thinkingBtn: "Thinking…",
    citationsTitle: "Policy & Matrix Citations",
    citationsEmpty: "Exact policy clauses & matrix citations appear here for every spoken answer.",
    approvalTitle: "Officer Approval Gate (HITL)",
    approvalEmpty: "No pending approvals. Ask by voice to create remediation tickets to see the Officer Approval Gate in action.",
    requestedBy: "Requested by",
    approveBtn: "Approve",
    cancelBtn: "Cancel",
    ticketsTitle: "Department Tickets",
    auditTrailTitle: "Immutable Audit Trail",
    auditTrailEmpty: "Every query, MCP call & approval is permanently logged here.",
    zeroMasterNote: "Zero Master Credentials Used",
    mobileTitle: "MyVoice Mobile App",
    mobilePromptHint: "Tap & Ask in Natural Voice",
    mobileSpeak: "SPEAK",
    mobileStop: "STOP",
    voiceSummary: "Voice Summary",
    startLiveBtn: "Start Live Audio",
    stopLiveBtn: "End Live Audio",
    interruptBtn: "Interrupt (Barge-In)",
    systemPromptBtn: "System Prompt",
    capturedKbTitle: "Captured Field Knowledge",
    capturedKbEmpty: "Say 'Note that...' to capture field updates directly into your department Knowledge Base.",
    quickPrompts: [
      "Tell me all unresolved critical cybersecurity audit findings for our department.",
      "MahaCitizen portal ka overdue critical NC-14 simple Hinglish mein samjhao.",
      "Who are the assigned auditors and which entities can be audited?",
      "Show our compliance matrix across CERT-In, MeitY, and DPDP standards.",
      "Note that NIC team scheduled TLS 1.3 upgrade for MahaCitizen portal tonight at 11 PM.",
      "Create high-priority ServiceNow tickets for the 3 overdue findings.",
    ],
  },
  hi: {
    appTitle: "MyVoice MyCyberSecurity — अधिकारी वॉइस कंसोल",
    appSubtitle: "आपकी आवाज़, आपकी साइबर सुरक्षा, आपका नियंत्रण · Google Gemini और 5 MCP माइक्रोसर्विसेज़ द्वारा संचालित",
    voiceOn: "वॉइस चालू",
    muted: "म्यूट",
    mobileView: "मोबाइल व्यू",
    desktopView: "डेस्कटॉप व्यू",
    connectedSystems: "जुड़े सिस्टम (5 MCP)",
    activeSwarm: "सक्रिय 6-एजेंट टीम",
    quickPromptsTitle: "1-क्लिक अधिकारी वॉइस प्रश्न",
    readyTitle: "आपके वॉइस आदेश के लिए तैयार",
    readyDesc: "नीचे माइक बटन दबाएं या कोई भी प्रश्न चुनें और सभी 5 सरकारी सुरक्षा सिस्टम से तुरंत उत्तर पाएं।",
    officerLabel: "अधिकारी",
    replayVoice: "आवाज़ दोबारा सुनें",
    remediationTitle: "समाधान के चरण (Remediation Steps):",
    agentTraceTitle: "लाइव मल्टी-एजेंट निष्पादन विवरण:",
    inputPlaceholder: "कोई भी ऑडिट, नीति, NC, SIEM अलर्ट या टिकट प्रश्न बोलें या लिखें…",
    listeningPlaceholder: "सुन रहा हूँ… कृपया अपना प्रश्न बोलें",
    askBtn: "पूछें",
    thinkingBtn: "जांच रहा हूँ…",
    citationsTitle: "नीति और मैट्रिक्स संदर्भ",
    citationsEmpty: "हर उत्तर के साथ सटीक नीति नियम और संदर्भ यहाँ दिखाई देते हैं।",
    approvalTitle: "अधिकारी अनुमोदन द्वार (HITL)",
    approvalEmpty: "कोई लंबित अनुमोदन नहीं है। टिकट बनाने के लिए बोलें और यहाँ अनुमोदन प्रक्रिया देखें।",
    requestedBy: "अनुरोधकर्ता",
    approveBtn: "स्वीकृत करें",
    cancelBtn: "रद्द करें",
    ticketsTitle: "विभाग के टिकट",
    auditTrailTitle: "स्थायी ऑडिट लॉग",
    auditTrailEmpty: "हर प्रश्न, MCP कॉल और अनुमोदन यहाँ स्थायी रूप से दर्ज होता है।",
    zeroMasterNote: "कोई मास्टर पासवर्ड उपयोग नहीं",
    mobileTitle: "MyVoice मोबाइल ऐप",
    mobilePromptHint: "टैप करें और हिन्दी में बोलकर पूछें",
    mobileSpeak: "बोलें",
    mobileStop: "रोकें",
    voiceSummary: "वॉइस सारांश",
    startLiveBtn: "लाइव ऑडियो शुरू करें",
    stopLiveBtn: "लाइव ऑडियो बंद करें",
    interruptBtn: "बीच में रोकें (Interrupt)",
    systemPromptBtn: "सिस्टम निर्देश",
    capturedKbTitle: "सहेजे गए फ़ील्ड नोट्स (KB)",
    capturedKbEmpty: "'नोट करें कि...' बोलकर फ़ील्ड अपडेट सीधे विभाग के नॉलेज बेस में सहेजें।",
    quickPrompts: [
      "हमारे मंत्रालय की सभी लंबित गंभीर ऑडिट कमियां बताएं।",
      "डिजिलॉकर API गेटवे की NC-14 त्रुटि को सरल भाषा में समझाएं और समाधान बताएं।",
      "हमारे मंत्रालय के नियुक्त CERT-In ऑडिटर कौन हैं और कौन से पोर्टल ऑडिट योग्य हैं?",
      "CERT-In, MeitY और DPDP मानकों का अनुपालन मैट्रिक्स दिखाएं।",
      "नोट करें कि उमंग पोर्टल का TLS 1.3 अपग्रेड आज रात 11 बजे तय है।",
      "3 बकाया गंभीर कमियों के लिए उच्च-प्राथमिकता टिकट बनाएं।",
    ],
  },
  mr: {
    appTitle: "MyVoice MyCyberSecurity — अधिकारी व्हॉईस कन्सोल",
    appSubtitle: "तुमचा आवाज, तुमची सायबर सुरक्षा, तुमचे नियंत्रण · Google Gemini आणि 5 MCP मायक्रोसर्व्हिसेसवर आधारित",
    voiceOn: "आवाज सुरू",
    muted: "म्यूट",
    mobileView: "मोबाईल व्ह्यू",
    desktopView: "डेस्कटॉप व्ह्यू",
    connectedSystems: "जोडलेल्या प्रणाली (5 MCP)",
    activeSwarm: "सक्रिय 6-एजंट टीम",
    quickPromptsTitle: "1-क्लिक अधिकारी व्हॉईस प्रश्न",
    readyTitle: "तुमच्या व्हॉईस कमांडसाठी तयार",
    readyDesc: "खालील माईक बटण दाबा किंवा कोणताही प्रश्न निवडा आणि सर्व 5 सरकारी सुरक्षा प्रणालींमधून त्वरित उत्तर मिळवा.",
    officerLabel: "अधिकारी",
    replayVoice: "आवाज पुन्हा ऐका",
    remediationTitle: "उपाययोजना (Remediation Steps):",
    agentTraceTitle: "लाइव्ह मल्टी-एजंट कार्यपद्धती:",
    inputPlaceholder: "ऑडिट, धोरण, NC, SIEM अलर्ट किंवा तिकीट प्रश्न बोला किंवा टाइप करा…",
    listeningPlaceholder: "ऐकत आहे… कृपया तुमचा प्रश्न बोला",
    askBtn: "विचारा",
    thinkingBtn: "तपासत आहे…",
    citationsTitle: "धोरण आणि मॅट्रिक्स संदर्भ",
    citationsEmpty: "प्रत्येक उत्तरासाठी अचूक धोरण नियम आणि संदर्भ येथे दिसतात.",
    approvalTitle: "अधिकारी मान्यता द्वार (HITL)",
    approvalEmpty: "कोणतीही प्रलंबित मान्यता नाही. तिकीट तयार करण्यासाठी बोला आणि येथे मान्यता प्रक्रिया पहा.",
    requestedBy: "विनंतीकर्ता",
    approveBtn: "मंजूर करा",
    cancelBtn: "रद्द करा",
    ticketsTitle: "विभागाची तिकिटे",
    auditTrailTitle: "कायमस्वरूपी ऑडिट लॉग",
    auditTrailEmpty: "प्रत्येक प्रश्न, MCP कॉल आणि मान्यता येथे कायमस्वरूपी नोंदवली जाते.",
    zeroMasterNote: "मास्टर पासवर्ड वापरलेला नाही",
    mobileTitle: "MyVoice मोबाईल अ‍ॅप",
    mobilePromptHint: "टॅप करा आणि मराठीत बोलून विचारा",
    mobileSpeak: "बोला",
    mobileStop: "थांबा",
    voiceSummary: "व्हॉईस सारांश",
    startLiveBtn: "लाइव्ह ऑडिओ सुरू करा",
    stopLiveBtn: "लाइव्ह ऑडिओ बंद करा",
    interruptBtn: "मध्येच थांबवा (Interrupt)",
    systemPromptBtn: "सिस्टम सूचना",
    capturedKbTitle: "जतन केलेल्या फील्ड नोंदी (KB)",
    capturedKbEmpty: "'नोंद करा की...' बोलून फील्ड अपडेट थेट विभागाच्या नॉलेज बेसमध्ये जतन करा.",
    quickPrompts: [
      "आमच्या मंत्रालयातील सर्व प्रलंबित गंभीर ऑडिट त्रुटी सांगा.",
      "डिजिलॉकर API गेटवेवरील NC-14 त्रुटी सोप्या भाषेत समजावून सांगा आणि उपाय सांगा.",
      "आमच्या मंत्रालयाचे नेमलेले CERT-In ऑडिटर कोण आहेत आणि कोणते पोर्टल ऑडिट योग्य आहेत?",
      "CERT-In, MeitY आणि DPDP मानकांचा कंप्लायन्स मॅट्रिक्स दाखवा.",
      "नोंद करा की उमंग पोर्टलचे TLS 1.3 अपग्रेड आज रात्री ११ वाजता नियोजित आहे.",
      "३ प्रलंबित गंभीर त्रुटींसाठी उच्च-प्राधान्य तिकिटे तयार करा.",
    ],
  },
};
