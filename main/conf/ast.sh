#!/bin/bash
while true
do
sleep 2
#echo "Running.."
for FILE in /helpline/holla/main/media/recordings/*.call
do
#echo "FILES"
if [[ -f $FILE ]]
then
        chown asterisk:asterisk $FILE
        /usr/bin/sudo /usr/bin/mv $FILE /var/spool/asterisk/outgoing/
        echo "File moved"
fi
done
done