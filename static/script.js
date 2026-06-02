const socket = io();

socket.on("message", function(msg) {

    const div = document.getElementById("messages");

    div.innerHTML += "<p>" + msg + "</p>";

});

function sendMessage() {

    const input = document.getElementById("message");

    socket.send(input.value);

    input.value = "";

}
