// Test data only, rendered by the unmodified production task UI.
const reviewFetch=window.fetch.bind(window);let reviewDecision=null;window.qaResetApproval=()=>{reviewDecision=null;window.qaApproval=undefined;window.qaApprovalAction=''};
window.fetch=async(input,init={})=>{
 const path=String(input);
 if(path==='/api/harness/status')return Response.json({active:reviewDecision===null,configured:true,job:{id:'approval-review',chatId:'review',state:reviewDecision===null?'approval':'cancelled',text:'',approval:reviewDecision===null?{id:17,method:'item/commandExecution/requestApproval',reason:'Permitir instalar as dependências deste projeto?',command:'npm install',cwd:'~/Projetos/Meu aplicativo'}:null}});
 if(path==='/api/harness/approve'){reviewDecision=JSON.parse(init.body).allow;window.qaApproval=reviewDecision;window.qaApprovalAction='approve';return Response.json({active:false})}
 if(path==='/api/harness/cancel'){reviewDecision=false;window.qaApproval=false;window.qaApprovalAction='stop';return Response.json({active:false})}
 return reviewFetch(input,init);
};
