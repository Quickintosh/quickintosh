.pragma library
function error(code) {
 const messages={
 cloud_invalid_address:'Enter a valid http:// or https:// server address.',
 cloud_invalid_port:'Enter a port between 1 and 65535.',
 cloud_connection_failed:'Could not connect. Check the server address and try again.',
 cloud_service_unavailable:'The cloud service is unavailable. Try again.',
 cloud_permissions:'Quickintosh could not access its private cloud configuration.',
 cloud_invalid_drive:'This drive is no longer connected.',
 cloud_invalid_provider:'Choose an available service.',
 cloud_invalid_name:'Enter a name with no more than 100 characters.',
 cloud_invalid_answer:'Choose a valid option or check the information you entered.',
 cloud_required:'Complete the required fields.',
 cloud_fuse_unavailable:'FUSE is unavailable. Install the FUSE 3 mount helper to connect cloud drives.',
 cloud_auth_expired:'Sign-in expired. Start the connection again.',
 cloud_auth_failed:'Sign-in failed. Check your account information and try again.',
 cloud_check_answer:'That information was not accepted. Check it and try again.',
 cloud_not_ready:'Finish signing in before adding this drive.',
 cloud_uploads_pending:'Wait for pending uploads to finish before disconnecting or reconnecting this drive.',
 cloud_drive_busy:'Close files opened from this drive, then try again.',
 cloud_mount_failed:'The drive could not be mounted. Check the connection and try again.',
 cloud_not_mounted:'This drive is reconnecting. Wait until it is connected before opening it.'
 }
 return messages[code] || 'The connection could not be completed. Try again.'
}
function status(value) { return ({connected:'Connected',reconnecting:'Reconnecting…',error:'Connection Needs Attention'})[value] || 'Connecting…' }
function question(name) {
 if (/2fa|verification/.test(name)) return 'Verification Code'
 return ({client_id:'OAuth Client ID',client_secret:'OAuth Client Secret',config_shared_client_id:'Connection Method',config_change_team_drive:'Shared Drive',config_driveid:'Drive',config_type:'Drive Type',config_team_drive:'Shared Drive',config_team_drive_id:'Shared Drive',config_choose_type:'Account Type',config_site_url:'Site Address',config_token:'Authorization Token'})[name] || 'Additional Information'
}
