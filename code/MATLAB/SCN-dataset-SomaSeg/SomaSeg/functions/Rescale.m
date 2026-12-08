function desiredImg = Rescale(img,desiredMin,desiredMax)

originalMinValue = double(min(min(img)));
originalMaxValue = double(max(max(img)));
originalRange = originalMaxValue - originalMinValue;
% Get a double image in the range desiredMin to desiredMax
desiredRange = desiredMax - desiredMin;
desiredImg = desiredRange * (double(img) - originalMinValue) / originalRange + desiredMin;

end