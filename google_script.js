// Google Apps Script for HR Quiz Bot Leaderboard

function doPost(e) {
  try {
    var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    var data = JSON.parse(e.postData.contents);
    
    // Check if valid data
    if (!data.name || data.score === undefined) {
      return ContentService.createTextOutput(JSON.stringify({ "status": "error", "message": "Missing name or score" }))
        .setMimeType(ContentService.MimeType.JSON);
    }
    
    // Append the score and timestamp
    sheet.appendRow([new Date(), data.name, data.score]);
    
    return ContentService.createTextOutput(JSON.stringify({ "status": "success", "message": "Score saved" }))
      .setMimeType(ContentService.MimeType.JSON);
      
  } catch (error) {
    return ContentService.createTextOutput(JSON.stringify({ "status": "error", "message": error.toString() }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}

function doGet(e) {
  try {
    var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    // Assuming Column A is Timestamp, Column B is Name, Column C is Score
    var dataRange = sheet.getDataRange();
    var values = dataRange.getValues();
    
    var responseData = [];
    
    // Skip the header row (assuming row 1 is headers)
    for (var i = 1; i < values.length; i++) {
        // Only include if there is a name and a score
        if (values[i][1] && values[i][2] !== "") {
          responseData.push({
            "timestamp": values[i][0],
            "name": values[i][1],
            "score": values[i][2]
          });
        }
    }
    
    // Sort descending by score
    responseData.sort(function(a, b) {
      return b.score - a.score;
    });
    
    return ContentService.createTextOutput(JSON.stringify({ "status": "success", "data": responseData }))
      .setMimeType(ContentService.MimeType.JSON);
      
  } catch (error) {
    return ContentService.createTextOutput(JSON.stringify({ "status": "error", "message": error.toString() }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}
