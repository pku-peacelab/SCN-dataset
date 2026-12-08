% -------------------------------------------------------------------------
%%% Writes images sequence to specified output folder
function write_video(color, output_folder, file_type, num_start)
    
    if ndims(color)>3
    % get video length in frames
    [~, ~, ~, length] = size(color);
    else
        length = size(color,3);
    end
    
    % create output folder and write output image sequence
    %rmdir(output_folder, 's');
%     mkdir(output_folder);
    Nindex = ceil(log10(length+1)); %wu: add Nindex 20191002
    for i = 1:length
%         write_path = sprintf(['%s/%0' num2str(Nindex) 'd.%s'], output_folder{num_start+i-1,1}, num_start+i-1, file_type); %wu: add Nindex 20191002
        write_path = output_folder{num_start+i-1,1};
        if ndims(color)>3
            imwrite(color(:,:,:,i), write_path);
        else
            imwrite(color(:,:,i), write_path);
        end
    end
    
%     % check result
%     if(~isdir(output_folder))
%         disp('Error: unable to write to output folder.');
%         return;     
%     end

end